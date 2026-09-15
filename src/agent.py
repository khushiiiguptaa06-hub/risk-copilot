import os
import re
import json
import warnings
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.chat_history import InMemoryChatMessageHistory
from src.tools import (
    get_transaction_details,
    get_user_profile,
    get_merchant_risk_profile,
    get_user_recent_velocity,
)

warnings.filterwarnings(
    "ignore",
    message=".*RunnableWithMessageHistory is deprecated.*"
)

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    raise ValueError(
        "GROQ_API_KEY is not set. Add your API key to the .env file."
    )

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0.0,
    api_key=groq_api_key,
)

SYSTEM_PROMPT = """
You are RiskCopilot, an AI Fraud Risk Analyst for an Indian UPI payment gateway.

The deterministic Risk Engine has already calculated the official risk score and verdict.

Your job is to explain the evidence behind that decision.

RULES:

1. Never invent or guess data.
2. Use only the supplied evidence.
3. Explain the strongest risk signals.
4. Compare transaction amount with avg_txn_amount.
5. Compare device_id with registered_device_id.
6. Compare transaction city with home_city.
7. Consider velocity_1h and recent transaction activity.
8. Consider KYC status and account age.
9. Consider merchant category, chargeback_rate and risk_tier.
10. Treat is_fraud as an additional signal, not the only reason.
11. Explain mitigating signals when they are relevant.
12. Do not change the official risk score.
13. Do not change the official verdict.
14. Recommended actions must match the official verdict.

Return exactly:

Reasoning:

- Reason 1
- Reason 2
- Reason 3
- Reason 4

Recommended Action:

- Action 1
- Action 2
- Action 3
"""

analysis_prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    MessagesPlaceholder(
        variable_name="chat_history",
        optional=True
    ),
    ("human", "{input}"),
])

store = {}


def get_session_history(session_id: str):
    if session_id not in store:
        store[session_id] = InMemoryChatMessageHistory()
    return store[session_id]


def extract_transaction_id(text: str):
    match = re.search(r"\bTXN_\d+\b", text.upper())

    if match:
        return match.group(0)

    return None


def parse_json_result(result):
    if not isinstance(result, str):
        return result

    try:
        return json.loads(result)
    except json.JSONDecodeError:
        return result


def get_first_record(result):
    parsed = parse_json_result(result)

    if isinstance(parsed, list) and parsed:
        if isinstance(parsed[0], dict):
            return parsed[0]

    if isinstance(parsed, dict):
        return parsed

    return {}


def run_tool(tool, argument):
    return tool.invoke(argument)


def calculate_risk_assessment(evidence):
    transaction = evidence.get("transaction", {})
    user = evidence.get("user", {})
    merchant = evidence.get("merchant", {})
    recent = evidence.get("recent", [])

    score = 0

    signals = {
        "amount": {
            "label": "Amount Deviation",
            "score": 0,
            "severity": "Low",
            "reason": "Transaction amount is within the user's normal range."
        },
        "device": {
            "label": "Device",
            "score": 0,
            "severity": "Low",
            "reason": "Transaction device matches the registered device."
        },
        "location": {
            "label": "Location",
            "score": 0,
            "severity": "Low",
            "reason": "Transaction city matches the user's home city."
        },
        "velocity": {
            "label": "Transaction Velocity",
            "score": 0,
            "severity": "Low",
            "reason": "Transaction velocity is within a normal range."
        },
        "merchant": {
            "label": "Merchant Risk",
            "score": 0,
            "severity": "Low",
            "reason": "Merchant risk indicators are limited."
        },
        "fraud_history": {
            "label": "Fraud History",
            "score": 0,
            "severity": "Low",
            "reason": "No strong recent fraud indicators were identified."
        },
        "kyc": {
            "label": "KYC",
            "score": 0,
            "severity": "Low",
            "reason": "User KYC status is verified."
        }
    }

    amount = transaction.get("amount")
    avg_amount = user.get("avg_txn_amount")

    try:
        amount = float(amount)
        avg_amount = float(avg_amount)

        if avg_amount > 0:
            ratio = amount / avg_amount

            if ratio >= 10:
                signals["amount"]["score"] = 30
                signals["amount"]["severity"] = "Critical"
                signals["amount"]["reason"] = (
                    f"Transaction amount is approximately {ratio:.1f}x "
                    f"the user's average transaction amount."
                )
            elif ratio >= 5:
                signals["amount"]["score"] = 25
                signals["amount"]["severity"] = "High"
                signals["amount"]["reason"] = (
                    f"Transaction amount is approximately {ratio:.1f}x "
                    f"the user's average transaction amount."
                )
            elif ratio >= 2:
                signals["amount"]["score"] = 15
                signals["amount"]["severity"] = "Medium"
                signals["amount"]["reason"] = (
                    f"Transaction amount is approximately {ratio:.1f}x "
                    f"the user's average transaction amount."
                )

            score += signals["amount"]["score"]
    except (TypeError, ValueError):
        pass

    device_id = transaction.get("device_id")
    registered_device_id = user.get("registered_device_id")

    if (
        device_id
        and registered_device_id
        and device_id != registered_device_id
    ):
        signals["device"]["score"] = 20
        signals["device"]["severity"] = "High"
        signals["device"]["reason"] = (
            f"Transaction device {device_id} differs from "
            f"registered device {registered_device_id}."
        )
        score += 20

    city = transaction.get("city")
    home_city = user.get("home_city")

    if (
        city
        and home_city
        and city.lower() != "unknown"
        and home_city.lower() != "unknown"
        and city.lower() != home_city.lower()
    ):
        signals["location"]["score"] = 15
        signals["location"]["severity"] = "Medium"
        signals["location"]["reason"] = (
            f"Transaction city {city} differs from the user's "
            f"home city {home_city}."
        )
        score += 15

    if city and str(city).lower() == "unknown":
        signals["location"]["score"] = 15
        signals["location"]["severity"] = "Medium"
        signals["location"]["reason"] = (
            "Transaction location is reported as Unknown."
        )
        score += 15

    velocity = transaction.get("velocity_1h")

    try:
        velocity = float(velocity)

        if velocity >= 20:
            signals["velocity"]["score"] = 20
            signals["velocity"]["severity"] = "Critical"
            signals["velocity"]["reason"] = (
                f"Very high transaction velocity detected: "
                f"{int(velocity)} transactions in one hour."
            )
        elif velocity >= 10:
            signals["velocity"]["score"] = 15
            signals["velocity"]["severity"] = "High"
            signals["velocity"]["reason"] = (
                f"High transaction velocity detected: "
                f"{int(velocity)} transactions in one hour."
            )
        elif velocity >= 5:
            signals["velocity"]["score"] = 8
            signals["velocity"]["severity"] = "Medium"
            signals["velocity"]["reason"] = (
                f"Elevated transaction velocity detected: "
                f"{int(velocity)} transactions in one hour."
            )

        score += signals["velocity"]["score"]
    except (TypeError, ValueError):
        pass

    merchant_risk = str(
        merchant.get("risk_tier", "")
    ).upper()

    merchant_category = str(
        merchant.get(
            "category",
            merchant.get("merchant_category", "")
        )
    ).lower()

    merchant_score = 0
    merchant_reasons = []

    if merchant_risk == "HIGH":
        merchant_score += 10
        merchant_reasons.append("merchant is classified as HIGH risk")

    try:
        chargeback_rate = float(
            merchant.get("chargeback_rate", 0)
        )

        if chargeback_rate >= 0.10:
            merchant_score += 10
            merchant_reasons.append(
                f"chargeback rate is {chargeback_rate * 100:.1f}%"
            )
        elif chargeback_rate >= 0.05:
            merchant_score += 5
            merchant_reasons.append(
                f"chargeback rate is {chargeback_rate * 100:.1f}%"
            )
        elif chargeback_rate >= 5:
            merchant_score += 10
            merchant_reasons.append(
                f"chargeback rate is {chargeback_rate:.1f}%"
            )
    except (TypeError, ValueError):
        pass

    if merchant_category in [
        "crypto",
        "cryptocurrency",
        "gambling"
    ]:
        merchant_score += 8
        merchant_reasons.append(
            f"merchant category is {merchant_category}"
        )

    signals["merchant"]["score"] = merchant_score

    if merchant_score >= 20:
        signals["merchant"]["severity"] = "Critical"
    elif merchant_score >= 15:
        signals["merchant"]["severity"] = "High"
    elif merchant_score >= 8:
        signals["merchant"]["severity"] = "Medium"

    if merchant_reasons:
        signals["merchant"]["reason"] = (
            "Merchant risk indicators include "
            + ", ".join(merchant_reasons)
            + "."
        )

    score += merchant_score

    fraud_score = 0

    if str(
        transaction.get("is_fraud", "")
    ).lower() in ["1", "true"]:
        fraud_score += 15

    recent_fraud_count = 0

    if isinstance(recent, list):
        for item in recent:
            if isinstance(item, dict):
                if str(
                    item.get("is_fraud", "")
                ).lower() in ["1", "true"]:
                    recent_fraud_count += 1

    if recent_fraud_count >= 2:
        fraud_score += 15
    elif recent_fraud_count == 1:
        fraud_score += 8

    signals["fraud_history"]["score"] = fraud_score

    if fraud_score >= 20:
        signals["fraud_history"]["severity"] = "Critical"
    elif fraud_score >= 15:
        signals["fraud_history"]["severity"] = "High"
    elif fraud_score >= 8:
        signals["fraud_history"]["severity"] = "Medium"

    fraud_reasons = []

    if str(
        transaction.get("is_fraud", "")
    ).lower() in ["1", "true"]:
        fraud_reasons.append(
            "transaction is marked as fraudulent"
        )

    if recent_fraud_count:
        fraud_reasons.append(
            f"{recent_fraud_count} recent transaction"
            f"{'s' if recent_fraud_count != 1 else ''} marked as fraudulent"
        )

    if fraud_reasons:
        signals["fraud_history"]["reason"] = (
            "Fraud indicators include "
            + " and ".join(fraud_reasons)
            + "."
        )

    score += fraud_score

    kyc_status = str(
        user.get("kyc_status", "")
    ).upper()

    if kyc_status and kyc_status != "VERIFIED":
        signals["kyc"]["score"] = 10
        signals["kyc"]["severity"] = "Medium"
        signals["kyc"]["reason"] = (
            f"User KYC status is {user.get('kyc_status')}."
        )
        score += 10

    score = min(score, 100)

    severe_signals = sum(
        1
        for signal in signals.values()
        if signal["severity"] == "Critical"
        or signal["severity"] == "High"
    )

    if score <= 25:
        level = "Low"
        verdict = "Approve"
    elif score <= 50:
        level = "Medium"
        verdict = "Manual Review"
    elif score <= 75:
        level = "High"
        verdict = "Manual Review"
    else:
        level = "Critical"

        if severe_signals >= 2:
            verdict = "Block"
        else:
            verdict = "Manual Review"

    if verdict == "Approve":
        actions = [
            "Approve the transaction.",
            "Continue standard transaction monitoring.",
            "No immediate intervention is required."
        ]
    elif verdict == "Manual Review":
        actions = [
            "Send the transaction for manual review.",
            "Verify the strongest suspicious signals.",
            "Apply enhanced monitoring to the account."
        ]
    else:
        actions = [
            "Block or hold the transaction pending investigation.",
            "Escalate the case to the fraud investigation team.",
            "Review recent activity and account security."
        ]

    return {
        "score": score,
        "level": level,
        "verdict": verdict,
        "signals": signals,
        "actions": actions,
        "severe_signals": severe_signals
    }


def calculate_fallback_score(evidence):
    assessment = calculate_risk_assessment(evidence)

    reasons = [
        signal["reason"]
        for signal in assessment["signals"].values()
        if signal["score"] > 0
    ]

    while len(reasons) < 4:
        reasons.append(
            "No additional strong risk signal was identified "
            "in the available evidence."
        )

    return (
        f"Risk Score: {assessment['level']} "
        f"({assessment['score']})\n\n"
        f"Verdict: {assessment['verdict']}\n\n"
        f"Reasoning:\n\n"
        f"- {reasons[0]}\n"
        f"- {reasons[1]}\n"
        f"- {reasons[2]}\n"
        f"- {reasons[3]}\n\n"
        f"Recommended Action:\n\n"
        f"- {assessment['actions'][0]}\n"
        f"- {assessment['actions'][1]}\n"
        f"- {assessment['actions'][2]}"
    )


def validate_output(output):
    if not output:
        return False

    required_sections = [
        "Reasoning:",
        "Recommended Action:",
    ]

    return all(
        section in output
        for section in required_sections
    )


def investigate_transaction(txn_id):
    transaction_result = run_tool(
        get_transaction_details,
        {"txn_id": txn_id}
    )

    transaction = get_first_record(transaction_result)

    if not transaction:
        return None, (
            f"Transaction {txn_id} could not be found "
            "or parsed from the database."
        )

    user_id = transaction.get("user_id")
    merchant_id = transaction.get("merchant_id")

    if not user_id:
        return None, "Transaction data does not contain a user_id."

    if not merchant_id:
        return None, "Transaction data does not contain a merchant_id."

    user_result = run_tool(
        get_user_profile,
        {"user_id": user_id}
    )

    user = get_first_record(user_result)

    merchant_result = run_tool(
        get_merchant_risk_profile,
        {"merchant_id": merchant_id}
    )

    merchant = get_first_record(merchant_result)

    recent_result = run_tool(
        get_user_recent_velocity,
        {"user_id": user_id}
    )

    recent = parse_json_result(recent_result)

    if not isinstance(recent, list):
        recent = []

    evidence = {
        "transaction": transaction,
        "user": user,
        "merchant": merchant,
        "recent": recent,
    }

    return evidence, None


def build_analysis_input(user_input, evidence):
    assessment = calculate_risk_assessment(evidence)

    return f"""
Investigate the transaction described by the user.

User request:
{user_input}

OFFICIAL DETERMINISTIC RISK ASSESSMENT:

Risk Score:
{assessment["score"]}/100

Risk Level:
{assessment["level"]}

Verdict:
{assessment["verdict"]}

Complete investigation evidence:

TRANSACTION DETAILS:
{json.dumps(evidence["transaction"], indent=2, default=str)}

USER PROFILE:
{json.dumps(evidence["user"], indent=2, default=str)}

MERCHANT RISK PROFILE:
{json.dumps(evidence["merchant"], indent=2, default=str)}

RECENT USER TRANSACTIONS:
{json.dumps(evidence["recent"], indent=2, default=str)}

Explain the official assessment.

Do not change the official score or verdict.

Return only:

Reasoning:

- Reason 1
- Reason 2
- Reason 3
- Reason 4

Recommended Action:

- Action 1
- Action 2
- Action 3
"""


if __name__ == "__main__":
    print("=" * 70)
    print("RISK COPILOT IS ONLINE")
    print("=" * 70)
    print("Type 'exit' or 'quit' to stop.\n")

    session_id = "demo_session"
    history = get_session_history(session_id)

    while True:
        try:
            user_input = input("You: ").strip()

            if not user_input:
                continue

            if user_input.lower() in ["exit", "quit"]:
                print("\nRiskCopilot signing off.")
                break

            txn_id = extract_transaction_id(user_input)

            if not txn_id:
                print(
                    "\nRiskCopilot: Please provide a transaction ID, "
                    "for example TXN_000641.\n"
                )
                continue

            evidence, error = investigate_transaction(txn_id)

            if error:
                print(f"\nInvestigation Error: {error}\n")
                continue

            assessment = calculate_risk_assessment(evidence)

            analysis_input = build_analysis_input(
                user_input,
                evidence
            )

            messages = analysis_prompt.format_messages(
                chat_history=history.messages,
                input=analysis_input,
            )

            response = llm.invoke(messages)
            output = str(response.content).strip()

            if not validate_output(output):
                output = calculate_fallback_score(evidence)

            history.add_user_message(user_input)
            history.add_ai_message(output)

            print("\n" + "=" * 70)
            print("RISK COPILOT VERDICT")
            print("=" * 70)
            print(
                f"Risk Score: {assessment['level']} "
                f"({assessment['score']})"
            )
            print(f"\nVerdict: {assessment['verdict']}\n")
            print(output)
            print("=" * 70 + "\n")

        except KeyboardInterrupt:
            print("\nRiskCopilot signing off.")
            break

        except Exception as e:
            print(f"\nAn error occurred: {e}\n")