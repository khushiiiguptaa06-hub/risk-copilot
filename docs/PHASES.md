=# RiskCopilot Development Phases

## Purpose

This document describes the development phases of the RiskCopilot project.

RiskCopilot is being developed incrementally. Each phase adds new capabilities to the system while keeping the existing functionality stable and testable.

The current project focuses on building an AI-powered UPI transaction fraud investigation system using LangChain, an LLM, database tools, and conversational memory.

---

# Phase 1: Project Foundation

## Objective

The objective of Phase 1 was to create the basic project structure and prepare the development environment.

## Completed Work

The following components were created:

- Python project environment
- Virtual environment
- Dependency management
- Environment variable configuration
- API key configuration
- Basic project structure
- Git repository initialization
- GitHub repository setup

## Important Files

```text
main.py
requirements.txt
pyproject.toml
uv.lock
.gitignore
.env
README.md
Result

The project environment was successfully configured and prepared for development.

Phase 2: Database Development
Objective

The objective of Phase 2 was to create a realistic UPI transaction dataset for fraud investigation.

The application requires transaction, user, and merchant information so that the AI agent can perform evidence-based analysis.

Database

The project uses SQLite.

Database file:

upi_risk_db.db
Database Tables

The database contains three main tables:

users
merchants
transactions
Users Table

Stores information about UPI users.

Important fields include:

user_id
name
email
kyc_status
account_age_days
avg_txn_amount
registered_device_id
home_city

This table provides the user's normal behavioral baseline.

Merchants Table

Stores information about merchants.

Important fields include:

merchant_id
name
mcc_code
category
onboarding_days_ago
chargeback_rate
risk_tier

This information helps determine merchant-related transaction risk.

Transactions Table

Stores UPI transaction information.

Important fields include:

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
Generated Dataset

The database currently contains:

Users: 100
Merchants: 50
Transactions: 5,000

The generated dataset contains both legitimate and fraudulent transactions.

Result

A local SQLite database was successfully created for fraud investigation.

Phase 3: Database Tool Development
Objective

The objective of Phase 3 was to connect the AI agent with the database.

Instead of allowing the LLM to directly execute SQL queries, predefined LangChain tools were created.

This creates a controlled interface between the AI agent and the database.

Available Tools
1. Transaction Details Tool
get_transaction_details

This tool retrieves complete information about a specific transaction.

The tool also retrieves related user and merchant information.

The transaction investigation normally begins with this tool.

2. User Profile Tool
get_user_profile

This tool retrieves the user's profile and behavioral baseline.

Important information includes:

KYC status
Account age
Average transaction amount
Registered device
Home city
3. Merchant Risk Profile Tool
get_merchant_risk_profile

This tool retrieves merchant risk information.

Important information includes:

Merchant category
Chargeback rate
Onboarding age
Risk tier
4. User Recent Velocity Tool
get_user_recent_velocity

This tool retrieves the user's five most recent transactions.

The information can be used to identify:

High transaction velocity
Device changes
Location changes
Amount spikes
Suspicious recent activity
Tool Testing

A separate testing file was created:

test_tools.py

Each tool was executed independently to verify that it correctly retrieves information from the database.

Result

The AI agent now has controlled access to transaction, user, merchant, and recent activity data.

Phase 4: AI Agent Development
Objective

The objective of Phase 4 was to create the RiskCopilot AI fraud investigation agent.

The agent acts as the central decision-making component of the application.

Components

The agent uses:

LangChain
ChatGroq
LLM
Tool Calling
Prompt Templates
Agent Executor
Agent Responsibilities

The AI agent is responsible for:

Understanding user requests
Determining which tools are required
Retrieving relevant information
Analyzing fraud indicators
Comparing transactions with user behavior
Evaluating merchant risk
Generating a final risk assessment
Investigation Flow
User Request
      │
      ▼
RiskCopilot Agent
      │
      ▼
Transaction Details Tool
      │
      ▼
Extract User and Merchant Information
      │
      ├───────────────┐
      ▼               ▼
User Profile     Merchant Profile
      │               │
      └───────┬───────┘
              │
              ▼
       Recent Activity
              │
              ▼
       Fraud Analysis
              │
              ▼
       Risk Assessment
              │
              ▼
        Final Verdict
Result

RiskCopilot can use an LLM together with database tools to investigate UPI transactions.

Phase 5: Fraud Analysis Rules
Objective

The objective of Phase 5 was to define consistent fraud investigation rules for the AI agent.

The agent must make evidence-based decisions instead of guessing.

Major Fraud Signals

The system analyzes:

Amount spikes
Device mismatch
Geographic mismatch
High transaction velocity
Merchant risk
Chargeback rate
KYC status
Recent transaction behavior
Example Investigation
Transaction Amount: ₹85,699

User Average Amount: ₹3,836

Registered Device: DEV_0001

Transaction Device: DEV_UNKNOWN_82569

Home City: Hyderabad

Transaction City: Unknown

Velocity: 50 transactions/hour

This transaction contains multiple suspicious indicators.

The agent should increase the risk level based on the combined evidence.

Result

Fraud analysis behavior is now documented and standardized.

Phase 6: Conversational Memory
Objective

The objective of Phase 6 is to add conversational memory to RiskCopilot.

Memory allows the AI agent to remember previous messages during the same session.

Without memory, every user request would be treated as an independent conversation.

Memory Component

RiskCopilot uses:

ChatMessageHistory

and:

RunnableWithMessageHistory
Session Storage

Conversation history is stored using:

store = {}

Each conversation receives a session ID.

Example:

session_id = "demo_session"

The session ID is used to retrieve the conversation history.

Memory Flow
User Message
      │
      ▼
Session ID
      │
      ▼
Chat Message History
      │
      ▼
Previous Conversation
+
Current Message
      │
      ▼
RiskCopilot Agent
      │
      ▼
Response
      │
      ▼
Store Response in History
Example Without Memory

User:

Investigate transaction TXN_000001

Agent:

Transaction investigated.

User:

What was suspicious about it?

Without memory, the agent may not know which transaction the user is referring to.

Example With Memory

User:

Investigate transaction TXN_000001

Agent:

The transaction has been investigated.

User:

What was suspicious about it?

Because conversation history is available, the agent can understand that:

it = TXN_000001

The agent can continue the previous investigation.

Current Memory Type

The current implementation uses in-memory session storage.

This means:

Application Running
        │
        ▼
Conversation History Available

However:

Application Stops
        │
        ▼
Conversation History Lost

The memory currently exists only while the application is running.

Limitations

The current memory system:

Is not persistent
Is stored in RAM
Is cleared when the application stops
Does not support long-term memory
Does not store conversations in a database
Future Improvements

Future versions could use:

SQLite chat history
Redis
PostgreSQL
LangGraph memory
Persistent user sessions
Long-term investigation history
Result

RiskCopilot can now maintain conversation context during an active session.

Phase 7: Interactive Application
Objective

The objective of this phase is to provide a simple interface for interacting with RiskCopilot.

Current Interface

The application currently uses a command-line interface.

Example:

RISK COPILOT IS ONLINE

The user can enter:

Investigate transaction TXN_000001

The agent analyzes the request and returns a fraud assessment.

The user can continue asking follow-up questions because conversational memory is enabled.

The session ends when the user enters:

exit
Result

The project now provides an interactive AI fraud investigation workflow.

Phase 8: Future Improvements

The current project provides a functional AI-powered fraud investigation system.

Future development may include:

Web Interface

Possible technologies:

Streamlit
FastAPI
React
Next.js
Persistent Memory

Conversation history could be stored in:

SQLite
PostgreSQL
Redis

This would allow users to continue previous investigations after restarting the application.

Advanced Fraud Detection

The project could integrate machine learning models such as:

Random Forest
XGBoost
Isolation Forest
Neural Networks

The ML model could generate a numerical fraud probability.

The AI agent could then combine:

Machine Learning Score
+
Transaction Analysis
+
User Behavior
+
Merchant Risk
+
Recent Activity

to produce a more advanced fraud assessment.

Real-Time Monitoring

Future versions could analyze transactions in real time.

Example:

Incoming Transaction
        │
        ▼
RiskCopilot
        │
        ▼
Fraud Analysis
        │
        ├── Low Risk ──────► Approve
        │
        ├── Medium Risk ───► Manual Review
        │
        └── High Risk ─────► Block
Investigation Dashboard

A future dashboard could display:

Recent transactions
Fraud alerts
High-risk users
High-risk merchants
Fraud statistics
Investigation history
Risk scores
Current Project Status
Completed
Project setup
SQLite database
Synthetic UPI dataset
Users table
Merchants table
Transactions table
LangChain tools
Tool testing
AI agent
Tool calling
Fraud investigation rules
Conversational memory
Command-line interface
Git repository
GitHub repository
Current Architecture
User
  │
  ▼
Command Line Interface
  │
  ▼
RiskCopilot AI Agent
  │
  ├──────────────┐
  ▼              ▼
LLM          Conversation Memory
  │
  ▼
LangChain Tools
  │
  ├──────────────┬──────────────┬──────────────┐
  ▼              ▼              ▼              ▼
Transaction    User          Merchant       Recent
Details        Profile       Risk           Activity
  │              │              │              │
  └──────────────┴──────────────┴──────────────┘
                         │
                         ▼
                   SQLite Database
                         │
                         ▼
                   Fraud Analysis
                         │
                         ▼
                    Risk Verdict
Project Direction

RiskCopilot is evolving from a basic LangChain learning project into a structured AI-powered fraud investigation system.

The current focus is on:

AI Agent
+
Database Tools
+
Fraud Analysis Rules
+
Conversational Memory

Future phases will focus on:

Persistent Memory
+
Machine Learning
+
Real-Time Fraud Detection
+
Web Interface
+
Production Architecture