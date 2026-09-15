# Architecture

## Overview

Risk Copilot is an AI-powered UPI transaction risk analysis system built using Python, LangChain, Groq, SQLite, and custom database tools.

The system investigates UPI transactions by retrieving transaction, user, merchant, and recent transaction activity from a local SQLite database. A LangChain agent uses an LLM to analyze this information and generate a fraud risk assessment.

The architecture follows a tool-calling agent pattern. The LLM does not directly guess transaction information or access the database. Instead, it uses predefined tools to retrieve relevant data before generating a decision.

---

# High-Level Architecture

```text
                    User
                      │
                      ▼
              ┌───────────────┐
              │   main.py     │
              │ Interactive   │
              │     CLI       │
              └───────┬───────┘
                      │
                      ▼
              ┌───────────────┐
              │ RiskCopilot   │
              │ LangChain     │
              │ Agent         │
              └───────┬───────┘
                      │
          ┌───────────┼───────────┐
          │           │           │
          ▼           ▼           ▼
    Transaction     User       Merchant
       Tool         Tool         Tool
          │           │           │
          └───────────┼───────────┘
                      │
                      ▼
              Recent Activity
                    Tool
                      │
                      ▼
              SQLite Database
                      │
          ┌───────────┼───────────┐
          │           │           │
          ▼           ▼           ▼
         Users    Merchants   Transactions
                      │
                      ▼
                Tool Results
                      │
                      ▼
                 Groq LLM
                      │
                      ▼
                Risk Analysis
                      │
                      ▼
              Final Risk Verdict
```

---

# System Components

## 1. User Interface

The application currently uses a command-line interface.

The user can ask questions such as:

```text
Investigate transaction TXN_000001
```

The request is passed to the LangChain agent for analysis.

The interactive loop continues until the user types:

```text
exit
```

---

## 2. LangChain Agent

The LangChain agent acts as the central decision-making component of the application.

The agent receives the user's request and determines which tools should be used to investigate the transaction.

The agent is configured using:

- ChatGroq
- LangChain Agent
- Tool Calling
- Prompt Template
- Message History

The agent follows instructions defined in the system prompt.

Important rules include:

- Fetch real data before making a decision.
- Compare the transaction with the user's normal behavior.
- Detect suspicious patterns.
- Provide a structured risk verdict.

---

## 3. LLM Layer

The application uses a Groq-hosted language model.

The model analyzes information retrieved from the database tools.

The LLM is responsible for:

- Understanding the user's request.
- Selecting appropriate tools.
- Interpreting transaction information.
- Comparing transaction behavior with user history.
- Identifying fraud indicators.
- Generating a final risk assessment.

The LLM does not directly access the SQLite database.

All database access happens through predefined tools.

---

## 4. Tool Layer

The system provides four LangChain tools.

### Transaction Details Tool

```text
get_transaction_details
```

This tool retrieves complete information about a specific transaction.

It returns information such as:

- Transaction ID
- User ID
- Merchant ID
- Transaction amount
- Timestamp
- Device ID
- IP address
- City
- UPI type
- Transaction velocity
- Fraud label
- User information
- Merchant information

This tool is normally used first when investigating a transaction.

---

### User Profile Tool

```text
get_user_profile
```

This tool retrieves the user's profile.

Important information includes:

- KYC status
- Account age
- Average transaction amount
- Registered device
- Home city

This information helps the agent establish the user's normal transaction baseline.

---

### Merchant Risk Tool

```text
get_merchant_risk_profile
```

This tool retrieves information about the merchant.

Important fields include:

- Merchant category
- Chargeback rate
- Merchant onboarding age
- Risk tier

The agent can use this information to determine whether the transaction involves a high-risk merchant.

---

### User Recent Velocity Tool

```text
get_user_recent_velocity
```

This tool retrieves the user's five most recent transactions.

The agent can analyze:

- Recent transaction amounts
- Transaction locations
- Devices
- UPI types
- Transaction velocity
- Fraud patterns

This helps detect unusual changes in recent user activity.

---

# Database Layer

The application uses SQLite as its local database.

Database file:

```text
upi_risk_db.db
```

The database contains three main tables.

---

## Users Table

Stores information about UPI users.

Important fields:

```text
user_id
name
email
kyc_status
account_age_days
avg_txn_amount
registered_device_id
home_city
```

The user table provides the behavioral baseline used for fraud analysis.

---

## Merchants Table

Stores information about merchants.

Important fields:

```text
merchant_id
name
mcc_code
category
onboarding_days_ago
chargeback_rate
risk_tier
```

Merchants are categorized into risk levels.

Possible risk tiers include:

```text
LOW
MEDIUM
HIGH
```

High-risk merchant categories include:

```text
Crypto
Gambling
```

---

## Transactions Table

Stores UPI transaction records.

Important fields include:

```text
txn_id
user_id
merchant_id
amount
timestamp
device_id
ip_address
city
upi_type
velocity_1h
status
is_fraud
```

The transactions table connects users and merchants using foreign keys.

---

# Database Relationships

```text
Users
  │
  │ user_id
  │
  ▼
Transactions
  ▲
  │
  │ merchant_id
  │
Merchants
```

A user can have multiple transactions.

A merchant can also receive multiple transactions.

---

# Fraud Detection Logic

The AI agent analyzes multiple signals before generating a decision.

## Amount Spike

The transaction amount is compared with the user's average transaction amount.

Example:

```text
Average Transaction Amount: ₹2,000

Current Transaction Amount: ₹40,000
```

A transaction significantly larger than the user's normal spending pattern could indicate suspicious activity.

---

## Device Mismatch

The transaction device is compared with the user's registered device.

Example:

```text
Registered Device: DEV_0001

Transaction Device: DEV_UNKNOWN_82569
```

A new or unknown device can increase the transaction risk.

---

## Geographic Mismatch

The transaction city is compared with the user's home city.

Example:

```text
Home City: Hyderabad

Transaction City: Lagos
```

A significant geographic mismatch may indicate suspicious activity.

---

## High Velocity

The system checks the transaction activity associated with the user.

High values for:

```text
velocity_1h
```

can indicate unusually high transaction activity and may increase the fraud risk.

---

## Merchant Risk

The merchant risk profile is analyzed.

High-risk categories include:

```text
Crypto
Gambling
```

A high chargeback rate or `HIGH` risk tier increases the transaction risk.

---

## KYC Status

The user's KYC status is also considered.

Possible values include:

```text
VERIFIED
PENDING
UNVERIFIED
```

Pending or unverified KYC status may represent an additional risk signal.

---

# Risk Analysis Flow

```text
User Request
      │
      ▼
LangChain Agent
      │
      ▼
Fetch Transaction Details
      │
      ▼
Extract User ID and Merchant ID
      │
      ├───────────────┐
      ▼               ▼
User Profile     Merchant Profile
      │               │
      └───────┬───────┘
              │
              ▼
      Recent User Activity
              │
              ▼
      Analyze Fraud Signals
              │
              ▼
       Calculate Risk Level
              │
              ▼
        Generate Verdict
```

---

# Final Risk Output

The AI agent provides a structured risk assessment.

The response includes:

- Risk Score
- Verdict
- Reasoning

Example:

```text
Risk Score: High (85)

Verdict: Block

Reasoning:
- The transaction amount is significantly higher than the user's normal spending pattern.
- The transaction was performed from an unknown device.
- The merchant belongs to a high-risk category.
```

Possible risk levels include:

```text
Low
Medium
High
Critical
```

Possible verdicts include:

```text
Approve
Manual Review
Block
```

---

# Conversation Memory

The application uses:

```text
RunnableWithMessageHistory
```

and:

```text
ChatMessageHistory
```

This allows the system to maintain conversation history during an active session.

Example:

```text
User:
Investigate TXN_000001

RiskCopilot:
Provides transaction analysis.

User:
What about the user's recent transactions?

RiskCopilot:
Continues the investigation using the conversation context.
```

The session history is managed using a session ID.

---

# Project Data Flow

```text
User Question
      │
      ▼
main.py
      │
      ▼
LangChain Prompt
      │
      ▼
LangChain Agent
      │
      ▼
Tool Selection
      │
      ▼
SQLite Queries
      │
      ▼
Database Results
      │
      ▼
LLM Analysis
      │
      ▼
Fraud Risk Assessment
      │
      ▼
Final Response
```

---

# Security Design

API keys are stored locally inside an environment file.

```text
.env
```

The environment file is excluded from Git using:

```text
.env
```

inside:

```text
.gitignore
```

This prevents API keys and other sensitive environment variables from being committed to GitHub.

The database tools use parameterized SQL queries.

Example:

```python
cursor.execute(query, params)
```

Parameterized queries help prevent SQL injection by separating SQL queries from user-provided parameters.

---

# Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application language |
| LangChain | Agent and tool orchestration |
| Groq | LLM inference |
| SQLite | Local database |
| Faker | Synthetic data generation |
| python-dotenv | Environment variable management |
| Git | Version control |
| GitHub | Remote repository hosting |

---

# Future Improvements

The current architecture can be extended with additional components.

Potential improvements include:

- FastAPI backend
- Streamlit or React frontend
- Real-time transaction ingestion
- Machine learning fraud detection models
- PostgreSQL database
- Redis for persistent session storage
- Authentication and role-based access control
- Logging and monitoring
- Automated fraud alerts
- Dedicated numerical risk scoring engine
- Transaction investigation dashboard
- Real-time fraud detection pipeline

---

# Conclusion

Risk Copilot follows a modular AI agent architecture where the LLM uses tools to retrieve structured data before generating a fraud risk assessment.

The architecture separates:

- User interaction
- Agent orchestration
- Tool execution
- Database access
- Conversation memory
- Risk analysis

This modular design makes the application easier to maintain and extend.

The current system provides a foundation that can later be expanded into a more advanced fraud detection and transaction monitoring platform.