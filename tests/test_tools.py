import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.tools import (
    get_transaction_details,
    get_user_profile,
    get_merchant_risk_profile,
    get_user_recent_velocity,
)


def test_transaction_details():
    print("Testing Transaction Details")
    result = get_transaction_details.invoke({"txn_id": "TXN_000001"})
    print(result)


def test_user_profile():
    print("Testing User Profile")
    result = get_user_profile.invoke({"user_id": "USR_0001"})
    print(result)


def test_merchant_risk_profile():
    print("Testing Merchant Risk Profile")
    result = get_merchant_risk_profile.invoke({"merchant_id": "MER_0001"})
    print(result)


def test_user_recent_velocity():
    print("Testing User Recent Velocity")
    result = get_user_recent_velocity.invoke({"user_id": "USR_0001"})
    print(result)


if __name__ == "__main__":
    test_transaction_details()
    print("-" * 60)

    test_user_profile()
    print("-" * 60)

    test_merchant_risk_profile()
    print("-" * 60)

    test_user_recent_velocity()