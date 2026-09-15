import sqlite3
import random
from faker import Faker
from datetime import datetime, timedelta

fake = Faker("en_IN")

random.seed(42)

DB_NAME = "upi_risk_db.db"

NUM_USERS = 100
NUM_MERCHANTS = 50
NUM_TRANSACTIONS = 5000
FRAUD_RATE = 0.10

conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()

cursor.execute("PRAGMA foreign_keys = ON")

cursor.execute("DROP TABLE IF EXISTS transactions")
cursor.execute("DROP TABLE IF EXISTS merchants")
cursor.execute("DROP TABLE IF EXISTS users")

cursor.execute("""
CREATE TABLE users (
    user_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    kyc_status TEXT NOT NULL,
    account_age_days INTEGER NOT NULL,
    avg_txn_amount REAL NOT NULL,
    registered_device_id TEXT NOT NULL,
    home_city TEXT NOT NULL
)
""")

cursor.execute("""
CREATE TABLE merchants (
    merchant_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    mcc_code INTEGER NOT NULL,
    category TEXT NOT NULL,
    onboarding_days_ago INTEGER NOT NULL,
    chargeback_rate REAL NOT NULL,
    risk_tier TEXT NOT NULL
)
""")

cursor.execute("""
CREATE TABLE transactions (
    txn_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    merchant_id TEXT NOT NULL,
    amount REAL NOT NULL,
    timestamp TEXT NOT NULL,
    device_id TEXT NOT NULL,
    ip_address TEXT NOT NULL,
    city TEXT NOT NULL,
    upi_type TEXT NOT NULL,
    velocity_1h INTEGER NOT NULL,
    status TEXT NOT NULL,
    is_fraud INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (merchant_id) REFERENCES merchants(merchant_id)
)
""")

print("Generating users...")

indian_cities = [
    "Delhi",
    "Mumbai",
    "Bengaluru",
    "Hyderabad",
    "Chennai",
    "Pune",
    "Kolkata",
    "Jaipur",
    "Ahmedabad",
    "Chandigarh"
]

users = []

for i in range(NUM_USERS):
    user_id = f"USR_{i + 1:04d}"

    users.append((
        user_id,
        fake.name(),
        fake.email(),
        random.choices(
            ["VERIFIED", "PENDING", "UNVERIFIED"],
            weights=[85, 10, 5]
        )[0],
        random.randint(30, 1500),
        round(random.uniform(500, 5000), 2),
        f"DEV_{i + 1:04d}",
        random.choice(indian_cities)
    ))

cursor.executemany("""
INSERT INTO users
VALUES (?, ?, ?, ?, ?, ?, ?, ?)
""", users)

print("Generating merchants...")

categories = [
    "Groceries",
    "Food_Delivery",
    "Ride_Sharing",
    "Utilities",
    "Electronics",
    "Gaming",
    "Crypto",
    "Gambling"
]

merchants = []

for i in range(NUM_MERCHANTS):
    merchant_id = f"MER_{i + 1:04d}"
    category = random.choice(categories)

    if category in ["Crypto", "Gambling"]:
        risk_tier = "HIGH"
        chargeback_rate = round(
            random.uniform(0.05, 0.15),
            3
        )

    elif category in ["Gaming", "Electronics"]:
        risk_tier = "MEDIUM"
        chargeback_rate = round(
            random.uniform(0.01, 0.05),
            3
        )

    else:
        risk_tier = "LOW"
        chargeback_rate = round(
            random.uniform(0.001, 0.01),
            3
        )

    merchants.append((
        merchant_id,
        fake.company(),
        random.randint(1000, 9999),
        category,
        random.randint(10, 1000),
        chargeback_rate,
        risk_tier
    ))

cursor.executemany("""
INSERT INTO merchants
VALUES (?, ?, ?, ?, ?, ?, ?)
""", merchants)

print(f"Generating {NUM_TRANSACTIONS:,} transactions...")

upi_types = [
    "Intent",
    "Collect",
    "QR_Scan",
    "Pay_Link"
]

transactions = []

high_risk_merchants = [
    merchant
    for merchant in merchants
    if merchant[6] == "HIGH"
]

for i in range(NUM_TRANSACTIONS):
    txn_id = f"TXN_{i + 1:06d}"

    user = random.choice(users)
    merchant = random.choice(merchants)

    user_id = user[0]
    merchant_id = merchant[0]

    user_avg_amount = user[5]
    registered_device = user[6]
    home_city = user[7]

    amount = round(
        random.uniform(
            max(50, user_avg_amount * 0.3),
            user_avg_amount * 2
        ),
        2
    )

    device_id = registered_device
    city = home_city
    velocity_1h = random.randint(1, 4)
    upi_type = random.choice(upi_types)
    status = "SUCCESS"
    is_fraud = 0

    if random.random() < FRAUD_RATE:
        is_fraud = 1

        fraud_type = random.choice([
            "amount_spike",
            "new_device",
            "high_risk_merchant",
            "geo_mismatch",
            "high_velocity",
            "multiple_signals"
        ])

        if fraud_type == "amount_spike":
            amount = round(
                user_avg_amount * random.uniform(10, 30),
                2
            )

        elif fraud_type == "new_device":
            device_id = (
                f"DEV_UNKNOWN_"
                f"{random.randint(10000, 99999)}"
            )

        elif fraud_type == "high_risk_merchant":
            merchant = random.choice(
                high_risk_merchants
            )
            merchant_id = merchant[0]

        elif fraud_type == "geo_mismatch":
            city = random.choice([
                "Lagos",
                "Dubai",
                "Moscow",
                "Unknown"
            ])

        elif fraud_type == "high_velocity":
            velocity_1h = random.randint(
                10,
                40
            )

        elif fraud_type == "multiple_signals":
            amount = round(
                user_avg_amount * random.uniform(10, 25),
                2
            )

            device_id = (
                f"DEV_UNKNOWN_"
                f"{random.randint(10000, 99999)}"
            )

            city = random.choice([
                "Lagos",
                "Dubai",
                "Unknown"
            ])

            velocity_1h = random.randint(
                15,
                50
            )

            merchant = random.choice(
                high_risk_merchants
            )

            merchant_id = merchant[0]

            upi_type = random.choice([
                "Collect",
                "Pay_Link"
            ])

    txn_time = datetime.now() - timedelta(
        hours=random.randint(1, 720)
    )

    if is_fraud == 1 and random.random() < 0.5:
        suspicious_hour = random.choice([
            1,
            2,
            3,
            4,
            23
        ])

        txn_time = txn_time.replace(
            hour=suspicious_hour,
            minute=random.randint(0, 59),
            second=random.randint(0, 59)
        )

    timestamp = txn_time.strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    ip_address = fake.ipv4()

    transactions.append((
        txn_id,
        user_id,
        merchant_id,
        amount,
        timestamp,
        device_id,
        ip_address,
        city,
        upi_type,
        velocity_1h,
        status,
        is_fraud
    ))

cursor.executemany("""
INSERT INTO transactions
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
""", transactions)

conn.commit()

fraud_count = sum(
    1
    for transaction in transactions
    if transaction[-1] == 1
)

legitimate_count = (
    NUM_TRANSACTIONS - fraud_count
)

print("\n" + "=" * 50)
print("DATABASE CREATED SUCCESSFULLY")
print("=" * 50)
print(f"Users:                    {len(users):,}")
print(f"Merchants:                {len(merchants):,}")
print(f"Transactions:             {len(transactions):,}")
print(f"Legitimate transactions:  {legitimate_count:,}")
print(f"Fraudulent transactions:  {fraud_count:,}")
print(
    f"Fraud rate:               "
    f"{(fraud_count / NUM_TRANSACTIONS) * 100:.2f}%"
)
print("=" * 50)

conn.close()

print(f"\nDatabase saved as: {DB_NAME}")