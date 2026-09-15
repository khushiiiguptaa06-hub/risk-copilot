import sqlite3
import json
from pathlib import Path
from langchain_core.tools import tool

DB_NAME = Path(__file__).resolve().parent.parent / "upi_risk_db.db"

def run_query(query, params = ()):
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(query, params)
        results = [dict(row) for row in cursor.fetchall()]
    return results

def format_results(results):
    return json.dumps(
        results,
        indent=2,
        default=str
    )        
@tool
def get_transaction_details(txn_id: str) -> str:
    """Fetch full details of a specific UPI transaction. Use this first when investigating a transaction ID."""

    query = """
        SELECT
            t.*,
            u.name AS user_name,
            u.kyc_status,
            u.account_age_days,
            u.avg_txn_amount,
            u.registered_device_id,
            u.home_city,
            m.name AS merchant_name,
            m.mcc_code,
            m.category AS merchant_category,
            m.onboarding_days_ago,
            m.chargeback_rate,
            m.risk_tier
        FROM transactions t
        JOIN users u
            ON t.user_id = u.user_id
        JOIN merchants m
            ON t.merchant_id = m.merchant_id
        WHERE t.txn_id = ?
    """

    results = run_query(query, (txn_id,))

    if not results:
        return f"Transaction {txn_id} not found in the database."

    return format_results(results)


@tool
def get_user_profile(user_id: str) -> str:
    """Fetch a user's profile including KYC status, account age, normal spending baseline, registered device, and home city."""

    query = """
        SELECT *
        FROM users
        WHERE user_id = ?
    """

    results = run_query(query, (user_id,))

    if not results:
        return f"User {user_id} not found."

    return format_results(results)


@tool
def get_merchant_risk_profile(merchant_id: str) -> str:
    """Fetch a merchant's risk profile including category, chargeback rate, onboarding age, and risk tier."""

    query = """
        SELECT *
        FROM merchants
        WHERE merchant_id = ?
    """

    results = run_query(query, (merchant_id,))

    if not results:
        return f"Merchant {merchant_id} not found."

    return format_results(results)


@tool
def get_user_recent_velocity(user_id: str) -> str:
    """Fetch the user's five most recent transactions to analyze recent transaction activity and velocity."""

    query = """
        SELECT
            txn_id,
            amount,
            timestamp,
            device_id,
            city,
            upi_type,
            velocity_1h,
            status,
            is_fraud
        FROM transactions
        WHERE user_id = ?
        ORDER BY timestamp DESC
        LIMIT 5
    """

    results = run_query(query, (user_id,))

    if not results:
        return f"No transactions found for user {user_id}."

    return format_results(results)


tools = [
    get_transaction_details,
    get_user_profile,
    get_merchant_risk_profile,
    get_user_recent_velocity
]    
