import streamlit as st
import sys
import sqlite3
from pathlib import Path
import re
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.agent import (
    extract_transaction_id,
    investigate_transaction,
    build_analysis_input,
    calculate_risk_assessment,
    calculate_fallback_score,
    validate_output,
    llm,
    analysis_prompt,
    InMemoryChatMessageHistory
)

DB_NAME = ROOT_DIR / "upi_risk_db.db"

st.set_page_config(
    page_title="RiskCopilot AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1550px;
    }

    .main-title {
        font-size: 3rem;
        font-weight: 800;
        margin-bottom: 0;
        letter-spacing: -1px;
    }

    .subtitle {
        color: #94A3B8;
        font-size: 1.05rem;
        margin-top: 0.3rem;
        margin-bottom: 2rem;
    }

    .metric-card {
        padding: 1.25rem;
        border-radius: 16px;
        border: 1px solid #334155;
        background: #111827;
        min-height: 125px;
    }

    .metric-label {
        color: #94A3B8;
        font-size: 0.9rem;
        margin-bottom: 0.5rem;
    }

    .metric-value {
        font-size: 1.7rem;
        font-weight: 750;
    }

    .risk-score {
        font-size: 2.4rem;
        font-weight: 800;
    }

    .section-title {
        font-size: 1.35rem;
        font-weight: 700;
        margin-top: 1.8rem;
        margin-bottom: 1rem;
    }

    .signal-card {
        padding: 1rem;
        border-radius: 14px;
        background: #111827;
        border: 1px solid #334155;
        margin-bottom: 0.8rem;
        min-height: 170px;
    }

    .signal-title {
        font-weight: 700;
        font-size: 1rem;
    }

    .signal-reason {
        color: #94A3B8;
        font-size: 0.86rem;
        margin-top: 0.4rem;
    }

    .signal-score {
        color: #CBD5E1;
        font-size: 0.85rem;
    }

    .timeline-item {
        border-left: 2px solid #475569;
        padding-left: 1.2rem;
        margin-left: 0.5rem;
        padding-bottom: 1rem;
    }

    .timeline-title {
        font-weight: 700;
    }

    .timeline-text {
        color: #94A3B8;
        font-size: 0.9rem;
    }

    .status-online {
        color: #22C55E;
        font-weight: 650;
    }

    .verdict-box {
        padding: 1.4rem;
        border-radius: 16px;
        border: 1px solid #334155;
        background: #111827;
        text-align: center;
    }

    .verdict-label {
        color: #94A3B8;
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 1px;
    }

    .verdict-value {
        font-size: 2rem;
        font-weight: 800;
        margin-top: 0.3rem;
    }

    .dashboard-note {
        color: #94A3B8;
        font-size: 0.9rem;
    }
    </style>
    """,
    unsafe_allow_html=True
)

if "investigation" not in st.session_state:
    st.session_state.investigation = None

if "investigation_history" not in st.session_state:
    st.session_state.investigation_history = []

def db_query(query, params=()):
    with sqlite3.connect(DB_NAME) as conn:
        return pd.read_sql_query(query, conn, params=params)

def money(value):
    try:
        return f"₹{float(value):,.2f}"
    except (TypeError, ValueError):
        return str(value)

def percentage(value):
    try:
        value = float(value)
        if value < 1:
            value *= 100
        return f"{value:.1f}%"
    except (TypeError, ValueError):
        return str(value)

def dashboard_score(row):
    score = 0
    amount = row.get("amount")
    avg_amount = row.get("avg_txn_amount")

    try:
        amount = float(amount)
        avg_amount = float(avg_amount)
        if avg_amount > 0:
            ratio = amount / avg_amount
            if ratio >= 10:
                score += 30
            elif ratio >= 5:
                score += 25
            elif ratio >= 2:
                score += 15
    except (TypeError, ValueError):
        pass

    if (
        str(row.get("device_id", "")).strip()
        and str(row.get("registered_device_id", "")).strip()
        and str(row.get("device_id")) != str(row.get("registered_device_id"))
    ):
        score += 20

    city = str(row.get("city", "")).strip()
    home_city = str(row.get("home_city", "")).strip()

    if (
        city
        and home_city
        and city.lower() != "unknown"
        and home_city.lower() != "unknown"
        and city.lower() != home_city.lower()
    ):
        score += 15

    try:
        velocity = float(row.get("velocity_1h"))
        if velocity >= 20:
            score += 20
        elif velocity >= 10:
            score += 15
        elif velocity >= 5:
            score += 8
    except (TypeError, ValueError):
        pass

    if str(row.get("risk_tier", "")).upper() == "HIGH":
        score += 10

    try:
        chargeback_rate = float(row.get("chargeback_rate", 0))
        if chargeback_rate >= 10:
            score += 10
        elif chargeback_rate >= 5:
            score += 5
    except (TypeError, ValueError):
        pass

    category = str(row.get("category", "")).lower()
    if category in ["crypto", "cryptocurrency", "gambling"]:
        score += 8

    if str(row.get("is_fraud", "")).lower() in ["1", "true"]:
        score += 15

    try:
        recent_fraud = int(row.get("recent_fraud_count", 0))
    except (TypeError, ValueError):
        recent_fraud = 0

    if recent_fraud >= 2:
        score += 15
    elif recent_fraud == 1:
        score += 8

    if str(row.get("kyc_status", "")).upper() not in ["", "VERIFIED"]:
        score += 10

    return min(score, 100)

def risk_level(score):
    if score <= 25:
        return "Low"
    if score <= 50:
        return "Medium"
    if score <= 75:
        return "High"
    return "Critical"

def load_dashboard_data():
    query = """
        SELECT
            t.txn_id,
            t.user_id,
            t.merchant_id,
            t.amount,
            t.timestamp,
            t.device_id,
            t.city,
            t.upi_type,
            t.velocity_1h,
            t.status,
            t.is_fraud,
            u.name AS user_name,
            u.kyc_status,
            u.account_age_days,
            u.avg_txn_amount,
            u.registered_device_id,
            u.home_city,
            m.name AS merchant_name,
            m.category,
            m.risk_tier,
            m.chargeback_rate,
            m.mcc_code
        FROM transactions t
        LEFT JOIN users u ON t.user_id = u.user_id
        LEFT JOIN merchants m ON t.merchant_id = m.merchant_id
        ORDER BY t.timestamp
    """

    df = db_query(query)

    if df.empty:
        return df

    recent_fraud_query = """
        SELECT
            t.user_id,
            t.txn_id,
            t.timestamp,
            t.is_fraud,
            ROW_NUMBER() OVER (
                PARTITION BY t.user_id
                ORDER BY t.timestamp DESC
            ) AS rn
        FROM transactions t
    """

    recent_df = db_query(recent_fraud_query)

    if not recent_df.empty:
        recent_df = recent_df[recent_df["rn"] <= 5].copy()
        recent_counts = (
            recent_df.groupby("user_id")["is_fraud"]
            .sum()
            .reset_index()
            .rename(columns={"is_fraud": "recent_fraud_count"})
        )
        df = df.merge(recent_counts, on="user_id", how="left")
    else:
        df["recent_fraud_count"] = 0

    df["recent_fraud_count"] = df["recent_fraud_count"].fillna(0)
    df["risk_score"] = df.apply(dashboard_score, axis=1)
    df["risk_level"] = df["risk_score"].apply(risk_level)
    df["verdict"] = df["risk_score"].apply(
        lambda score: "Approve" if score <= 25 else "Manual Review"
    )

    critical_mask = (df["risk_score"] > 75) & (
        (df["is_fraud"] == 1) |
        (df["recent_fraud_count"] >= 2) |
        (df["velocity_1h"] >= 20)
    )
    df.loc[critical_mask, "verdict"] = "Block"

    return df

def render_dashboard():
    st.markdown(
        '<div class="section-title">Fraud Monitoring Dashboard</div>',
        unsafe_allow_html=True
    )

    dashboard_df = load_dashboard_data()

    if dashboard_df.empty:
        st.warning("No transaction data found in the database.")
        return

    total_transactions = len(dashboard_df)
    fraud_transactions = int(dashboard_df["is_fraud"].sum())
    blocked_transactions = (dashboard_df["verdict"] == "Block").sum()
    review_transactions = (dashboard_df["verdict"] == "Manual Review").sum()
    approved_transactions = (dashboard_df["verdict"] == "Approve").sum()
    fraud_rate = (fraud_transactions / total_transactions) * 100 if total_transactions else 0

    metric1, metric2, metric3, metric4, metric5 = st.columns(5)

    with metric1:
        st.metric("Total Transactions", f"{total_transactions:,}")

    with metric2:
        st.metric("Fraud Flags", f"{fraud_transactions:,}")

    with metric3:
        st.metric("Blocked", f"{blocked_transactions:,}")

    with metric4:
        st.metric("Manual Review", f"{review_transactions:,}")

    with metric5:
        st.metric("Fraud Flag Rate", f"{fraud_rate:.1f}%")

    st.markdown(
        '<div class="dashboard-note">Dashboard analytics are calculated from the SQLite transaction dataset using the same risk-signal concepts used by the investigation engine.</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="section-title">Risk Overview</div>',
        unsafe_allow_html=True
    )

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        risk_counts = (
            dashboard_df["risk_level"]
            .value_counts()
            .reindex(["Low", "Medium", "High", "Critical"])
            .fillna(0)
            .astype(int)
            .rename_axis("Risk Level")
            .reset_index(name="Transactions")
        )

        st.markdown("#### Risk Distribution")
        st.bar_chart(
            risk_counts.set_index("Risk Level"),
            y="Transactions",
            height=320
        )

    with chart_col2:
        verdict_counts = (
            dashboard_df["verdict"]
            .value_counts()
            .reindex(["Approve", "Manual Review", "Block"])
            .fillna(0)
            .astype(int)
            .rename_axis("Verdict")
            .reset_index(name="Transactions")
        )

        st.markdown("#### Verdict Distribution")
        st.bar_chart(
            verdict_counts.set_index("Verdict"),
            y="Transactions",
            height=320
        )

    st.markdown(
        '<div class="section-title">Transaction Analytics</div>',
        unsafe_allow_html=True
    )

    amount_col, category_col = st.columns(2)

    with amount_col:
        amount_df = dashboard_df[
            ["timestamp", "amount"]
        ].copy()
        amount_df["timestamp"] = pd.to_datetime(
            amount_df["timestamp"],
            errors="coerce"
        )
        amount_df = amount_df[amount_df["timestamp"].notna()]
        amount_df = (
            amount_df.set_index("timestamp")
            .resample("D")["amount"]
            .sum()
            .reset_index()
        )

        st.markdown("#### Transaction Volume by Day")
        if not amount_df.empty:
            st.line_chart(
                amount_df.set_index("timestamp"),
                y="amount",
                height=320
            )

    with category_col:
        category_df = (
            dashboard_df.groupby("category")
            .agg(
                Transactions=("txn_id", "count"),
                Fraud=("is_fraud", "sum")
            )
            .sort_values(by="Transactions", ascending=False)
            .head(10)
        )

        st.markdown("#### Merchant Category Activity")
        if not category_df.empty:
            st.bar_chart(
                category_df[["Transactions", "Fraud"]],
                height=320
            )

    st.markdown(
        '<div class="section-title">Risk Signal Analytics</div>',
        unsafe_allow_html=True
    )

    signal_rows = []

    amount_spike = 0
    device_mismatch = 0
    location_mismatch = 0
    high_velocity = 0
    high_merchant_risk = 0
    risky_category = 0
    non_verified_kyc = 0
    recent_fraud = 0

    for _, row in dashboard_df.iterrows():
        try:
            amount = float(row["amount"])
            avg = float(row["avg_txn_amount"])
            if avg > 0 and amount / avg >= 2:
                amount_spike += 1
        except (TypeError, ValueError):
            pass

        if (
            str(row["device_id"]) != str(row["registered_device_id"])
            and str(row["device_id"]) not in ["None", "nan"]
            and str(row["registered_device_id"]) not in ["None", "nan"]
        ):
            device_mismatch += 1

        city = str(row["city"]).lower()
        home_city = str(row["home_city"]).lower()
        if (
            city not in ["", "unknown", "none", "nan"]
            and home_city not in ["", "unknown", "none", "nan"]
            and city != home_city
        ):
            location_mismatch += 1

        try:
            if float(row["velocity_1h"]) >= 10:
                high_velocity += 1
        except (TypeError, ValueError):
            pass

        if str(row["risk_tier"]).upper() == "HIGH":
            high_merchant_risk += 1

        if str(row["category"]).lower() in [
            "crypto",
            "cryptocurrency",
            "gambling"
        ]:
            risky_category += 1

        if str(row["kyc_status"]).upper() not in ["", "VERIFIED", "NAN"]:
            non_verified_kyc += 1

        if float(row.get("recent_fraud_count", 0)) > 0:
            recent_fraud += 1

    signal_rows = [
        ("Amount Deviation", amount_spike),
        ("Device Mismatch", device_mismatch),
        ("Location Mismatch", location_mismatch),
        ("High Velocity", high_velocity),
        ("High Merchant Risk", high_merchant_risk),
        ("Crypto / Gambling", risky_category),
        ("Non-Verified KYC", non_verified_kyc),
        ("Recent Fraud History", recent_fraud)
    ]

    signal_df = pd.DataFrame(
        signal_rows,
        columns=["Risk Signal", "Transactions"]
    ).sort_values(by="Transactions", ascending=False)

    st.bar_chart(
        signal_df.set_index("Risk Signal"),
        y="Transactions",
        height=380
    )

    st.markdown(
        '<div class="section-title">Highest-Risk Transactions</div>',
        unsafe_allow_html=True
    )

    top_risk_columns = [
        "txn_id",
        "amount",
        "risk_score",
        "risk_level",
        "verdict",
        "category",
        "velocity_1h",
        "is_fraud"
    ]

    top_risk = dashboard_df.loc[:, top_risk_columns].copy()
    top_risk = top_risk.sort_values("risk_score", ascending=False)
    top_risk = top_risk.head(15).copy()

    top_risk["amount"] = top_risk["amount"].apply(money)
    top_risk.columns = [
        "Transaction",
        "Amount",
        "Risk Score",
        "Risk Level",
        "Verdict",
        "Category",
        "Velocity",
        "Fraud Flag"
    ]

    st.dataframe(
        top_risk,
        width="stretch",
        hide_index=True
    )

    st.markdown(
        '<div class="section-title">Verdict Summary</div>',
        unsafe_allow_html=True
    )

    summary_col1, summary_col2, summary_col3 = st.columns(3)

    with summary_col1:
        st.metric("Approved", f"{approved_transactions:,}")

    with summary_col2:
        st.metric("Manual Review", f"{review_transactions:,}")

    with summary_col3:
        st.metric("Blocked", f"{blocked_transactions:,}")

with st.sidebar:
    st.markdown("## 🛡️ RiskCopilot")

    st.markdown(
        '<p class="status-online">● System Online</p>',
        unsafe_allow_html=True
    )

    st.divider()

    st.markdown("### Investigation")

    transaction_input = st.text_input(
        "Transaction ID",
        placeholder="TXN_000001"
    )

    investigate_button = st.button(
        "Investigate Transaction",
        width="stretch",
        type="primary"
    )

    st.divider()

    st.markdown("### Navigation")

    dashboard_button = st.button(
        "Fraud Dashboard",
        width="stretch"
    )

    investigation_button = st.button(
        "Transaction Investigation",
        width="stretch"
    )

    if "view" not in st.session_state:
        st.session_state.view = "dashboard"

    if dashboard_button:
        st.session_state.view = "dashboard"

    if investigation_button:
        st.session_state.view = "investigation"

    st.divider()

    st.caption("AI Fraud Investigation Engine")
    st.caption("LangChain + Groq + SQLite")

st.markdown(
    '<div class="main-title">🛡️ RiskCopilot AI</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Real-Time UPI Fraud & Merchant Risk Analyzer</div>',
    unsafe_allow_html=True
)

if investigate_button:
    st.session_state.view = "investigation"

if st.session_state.view == "dashboard":
    render_dashboard()

if st.session_state.view == "investigation":
    if investigate_button:
        txn_id = extract_transaction_id(transaction_input)

        if not txn_id:
            st.error(
                "Please enter a valid transaction ID such as TXN_000641."
            )
        else:
            with st.spinner(f"Investigating {txn_id}..."):
                evidence, error = investigate_transaction(txn_id)

                if error:
                    st.error(error)
                    st.session_state.investigation = None
                else:
                    assessment = calculate_risk_assessment(evidence)

                    analysis_input = build_analysis_input(
                        f"Investigate {txn_id}",
                        evidence
                    )

                    history = InMemoryChatMessageHistory()

                    messages = analysis_prompt.format_messages(
                        chat_history=history.messages,
                        input=analysis_input
                    )

                    response = llm.invoke(messages)
                    ai_output = str(
                        response.content
                    ).strip()

                    if not validate_output(ai_output):
                        ai_output = calculate_fallback_score(
                            evidence
                        )

                    st.session_state.investigation = {
                        "txn_id": txn_id,
                        "evidence": evidence,
                        "assessment": assessment,
                        "ai_output": ai_output
                    }

                    st.session_state.investigation_history.append(
                        {
                            "txn_id": txn_id,
                            "score": assessment["score"],
                            "level": assessment["level"],
                            "verdict": assessment["verdict"]
                        }
                    )

    if st.session_state.investigation:
        investigation = st.session_state.investigation

        evidence = investigation["evidence"]
        assessment = investigation["assessment"]
        ai_output = investigation["ai_output"]

        transaction = evidence["transaction"]
        user = evidence["user"]
        merchant = evidence["merchant"]
        recent = evidence["recent"]

        score = assessment["score"]
        level = assessment["level"]
        verdict = assessment["verdict"]
        signals = assessment["signals"]

        st.markdown(
            f"### Investigation: `{investigation['txn_id']}`"
        )

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-label">RISK SCORE</div>
                    <div class="risk-score">{score}<span style="font-size:1rem;color:#64748B;"> / 100</span></div>
                    <div>{level}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

        with col2:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-label">RISK LEVEL</div>
                    <div class="metric-value">{level}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

        with col3:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-label">VERDICT</div>
                    <div class="metric-value">{verdict}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

        with col4:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-label">TRANSACTION AMOUNT</div>
                    <div class="metric-value">{money(transaction.get("amount", 0))}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

        st.divider()

        st.markdown(
            '<div class="section-title">Risk Signal Analysis</div>',
            unsafe_allow_html=True
        )

        signal_columns = st.columns(4)

        for index, (key, signal) in enumerate(signals.items()):
            with signal_columns[index % 4]:
                severity = signal["severity"]

                if severity == "Critical":
                    icon = "🔴"
                elif severity == "High":
                    icon = "🟠"
                elif severity == "Medium":
                    icon = "🟡"
                else:
                    icon = "🟢"

                st.markdown(
                    f"""
                    <div class="signal-card">
                        <div class="signal-title">
                            {icon} {signal['label']}
                        </div>
                        <div style="margin-top:0.4rem;font-weight:650;">
                            {severity}
                        </div>
                        <div class="signal-score">
                            Risk contribution: +{signal['score']}
                        </div>
                        <div class="signal-reason">
                            {signal['reason']}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

        st.divider()

        st.markdown(
            '<div class="section-title">Investigation Timeline</div>',
            unsafe_allow_html=True
        )

        timeline = [
            (
                "Transaction Identified",
                f"Transaction {transaction.get('txn_id', 'N/A')} was retrieved from the database."
            ),
            (
                "User Profile Retrieved",
                f"Profile for {user.get('name', 'N/A')} was loaded."
            ),
            (
                "Merchant Risk Checked",
                f"{merchant.get('name', 'N/A')} was evaluated for merchant-level risk."
            ),
            (
                "Velocity Analyzed",
                f"{transaction.get('velocity_1h', 'N/A')} transactions detected in the last hour."
            ),
            (
                "Risk Engine Decision",
                f"Deterministic assessment produced {level} risk with score {score}/100."
            ),
            (
                "AI Explanation Generated",
                "LLM analyzed the evidence and generated the investigation explanation."
            )
        ]

        for title, text in timeline:
            st.markdown(
                f"""
                <div class="timeline-item">
                    <div class="timeline-title">● {title}</div>
                    <div class="timeline-text">{text}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

        st.divider()

        st.markdown(
            '<div class="section-title">Transaction Details</div>',
            unsafe_allow_html=True
        )

        transaction_col1, transaction_col2, transaction_col3 = st.columns(3)

        with transaction_col1:
            st.write("**Transaction ID**")
            st.write(transaction.get("txn_id", "N/A"))

            st.write("**Amount**")
            st.write(money(transaction.get("amount", 0)))

            st.write("**UPI Type**")
            st.write(transaction.get("upi_type", "N/A"))

        with transaction_col2:
            st.write("**Timestamp**")
            st.write(transaction.get("timestamp", "N/A"))

            st.write("**Device ID**")
            st.write(transaction.get("device_id", "N/A"))

            st.write("**City**")
            st.write(transaction.get("city", "N/A"))

        with transaction_col3:
            st.write("**Velocity (1h)**")
            st.write(transaction.get("velocity_1h", "N/A"))

            st.write("**Status**")
            st.write(transaction.get("status", "N/A"))

            st.write("**Fraud Flag**")
            st.write(transaction.get("is_fraud", "N/A"))

        st.divider()

        user_col, merchant_col = st.columns(2)

        with user_col:
            st.markdown(
                '<div class="section-title">User Profile</div>',
                unsafe_allow_html=True
            )

            st.write(f"**Name:** {user.get('name', 'N/A')}")
            st.write(f"**User ID:** {user.get('user_id', 'N/A')}")
            st.write(f"**KYC Status:** {user.get('kyc_status', 'N/A')}")
            st.write(
                f"**Account Age:** {user.get('account_age_days', 'N/A')} days"
            )
            st.write(
                f"**Average Transaction:** {money(user.get('avg_txn_amount', 0))}"
            )
            st.write(
                f"**Registered Device:** {user.get('registered_device_id', 'N/A')}"
            )
            st.write(
                f"**Home City:** {user.get('home_city', 'N/A')}"
            )

        with merchant_col:
            st.markdown(
                '<div class="section-title">Merchant Risk Profile</div>',
                unsafe_allow_html=True
            )

            st.write(f"**Merchant:** {merchant.get('name', 'N/A')}")
            st.write(f"**Merchant ID:** {merchant.get('merchant_id', 'N/A')}")
            st.write(f"**Category:** {merchant.get('category', 'N/A')}")
            st.write(f"**Risk Tier:** {merchant.get('risk_tier', 'N/A')}")
            st.write(
                f"**Chargeback Rate:** {percentage(merchant.get('chargeback_rate', 0))}"
            )
            st.write(f"**MCC Code:** {merchant.get('mcc_code', 'N/A')}")
            st.write(
                f"**Onboarding Age:** {merchant.get('onboarding_days_ago', 'N/A')} days"
            )

        st.divider()

        st.markdown(
            '<div class="section-title">Recent User Transactions</div>',
            unsafe_allow_html=True
        )

        if recent:
            recent_df = pd.DataFrame(recent)
            st.dataframe(
                recent_df,
                width="stretch",
                hide_index=True
            )
        else:
            st.info("No recent transaction history available.")

        st.divider()

        ai_col, action_col = st.columns([1.5, 1])

        with ai_col:
            st.markdown(
                '<div class="section-title">AI Investigation</div>',
                unsafe_allow_html=True
            )

            reasoning_match = re.search(
                r"Reasoning:\s*(.*?)(?:Recommended Action:|$)",
                ai_output,
                re.DOTALL | re.IGNORECASE
            )

            if reasoning_match:
                reasoning_text = reasoning_match.group(1).strip()
            else:
                reasoning_text = ai_output

            st.markdown(reasoning_text)

        with action_col:
            st.markdown(
                '<div class="section-title">Recommended Action</div>',
                unsafe_allow_html=True
            )

            for action in assessment["actions"]:
                st.markdown(f"- {action}")

        st.divider()

        st.markdown(
            '<div class="section-title">Decision Summary</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            f"""
            <div class="verdict-box">
                <div class="verdict-label">Official Risk Decision</div>
                <div class="verdict-value">
                    {level} · {score}/100 · {verdict}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    else:
        st.markdown("### Start an Investigation")

        st.info(
            "Enter any transaction ID in the sidebar to analyze transaction, user, merchant, velocity and fraud signals."
        )

        st.markdown("### Investigation Pipeline")

        pipeline_col1, pipeline_col2, pipeline_col3, pipeline_col4 = st.columns(4)

        with pipeline_col1:
            st.markdown("### 01\nTransaction\nEvidence")

        with pipeline_col2:
            st.markdown("### 02\nRisk\nEngine")

        with pipeline_col3:
            st.markdown("### 03\nAI\nExplanation")

        with pipeline_col4:
            st.markdown("### 04\nFraud\nDecision")
