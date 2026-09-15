# Setup Guide

## Overview

This guide explains how to set up and run the RiskCopilot project locally.

RiskCopilot is a LangChain-based AI fraud investigation system that analyzes simulated UPI transactions stored in a SQLite database.

---

# 1. Prerequisites

Before running the project, make sure the following software is installed.

- Python 3.10 or later
- Git
- A Groq API key

Verify Python installation:

```bash
python --version
```

Verify Git installation:

```bash
git --version
```

---

# 2. Clone the Repository

Clone the RiskCopilot repository:

```bash
git clone https://github.com/khushiiiguptaa06-hub/risk-copilot.git
```

Move into the project directory:

```bash
cd risk-copilot
```

---

# 3. Create a Virtual Environment

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

After activation, the terminal should show:

```text
(.venv)
```

---

# 4. Install Dependencies

Install the required packages:

```bash
pip install -r requirements.txt
```

The main dependencies include:

- LangChain
- LangChain Core
- LangChain Community
- LangChain Groq
- Python Dotenv
- Faker

---

# 5. Configure Environment Variables

Create a file named:

```text
.env
```

Add your Groq API key:

```text
GROQ_API_KEY=your_groq_api_key_here
```

Do not upload the `.env` file to GitHub.

The `.gitignore` file should contain:

```text
.env
```

This prevents API keys and other environment variables from being committed to the repository.

---

# 6. Generate the Database

The project uses a SQLite database named:

```text
upi_risk_db.db
```

The database contains simulated:

- Users
- Merchants
- UPI transactions

Run the database setup script:

```powershell
.\.venv\Scripts\python.exe .\src\setup_db.py
```

Expected output:

```text
Generating users...
Generating merchants...
Generating 5,000 transactions...

DATABASE CREATED SUCCESSFULLY
```

The script generates:

```text
Users: 100
Merchants: 50
Transactions: 5,000
```

The generated database file will be:

```text
upi_risk_db.db
```

---

# 7. Test the Database Tools

Before running the AI agent, test the LangChain database tools.

Run:

```powershell
.\.venv\Scripts\python.exe .\tests\test_tools.py
```

The test script verifies the following tools:

```text
get_transaction_details
get_user_profile
get_merchant_risk_profile
get_user_recent_velocity
```

Successful output should display transaction, user, merchant, and recent transaction information.

---

# 8. Run RiskCopilot

Start the application using:

```powershell
.\.venv\Scripts\python.exe .\main.py
```

The application should display:

```text
RISK COPILOT IS ONLINE
```

You can now ask RiskCopilot to investigate a transaction.

Example:

```text
Investigate transaction TXN_000001
```

RiskCopilot will:

1. Understand the investigation request.
2. Retrieve transaction information.
3. Retrieve user information when necessary.
4. Retrieve merchant risk information when necessary.
5. Analyze recent transaction activity.
6. Detect suspicious fraud signals.
7. Generate a risk assessment.
8. Provide a final verdict.

---

# 9. Example Investigation

Example user request:

```text
Investigate transaction TXN_000001
```

The agent may retrieve:

```text
Transaction Details
        ↓
User Profile
        ↓
Merchant Risk Profile
        ↓
Recent User Activity
        ↓
Fraud Signal Analysis
        ↓
Final Verdict
```

The final response follows the format:

```text
Risk Score: High (85)

Verdict: Manual Review

Reasoning:
- The transaction amount is significantly higher than the user's normal average.
- The transaction originated from an unknown device.
- The merchant has a high-risk profile.
```

---

# 10. Exit the Application

To stop the interactive application, type:

```text
exit
```

---

# Troubleshooting

## Python Command Not Found

If the `python` command is not recognized, run Python using the virtual environment directly:

```powershell
.\.venv\Scripts\python.exe
```

For example:

```powershell
.\.venv\Scripts\python.exe .\main.py
```

---

## Database Not Found

If the application cannot find:

```text
upi_risk_db.db
```

Run the database setup script again:

```powershell
.\.venv\Scripts\python.exe .\src\setup_db.py
```

---

## Missing API Key

If the Groq API key is missing, make sure the `.env` file exists in the project root.

Example:

```text
GROQ_API_KEY=your_groq_api_key_here
```

Also make sure the application loads environment variables using:

```python
load_dotenv()
```

---

## Import Errors

Make sure the virtual environment is active and all dependencies are installed:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

# Project Execution Flow

```text
Clone Repository
        ↓
Create Virtual Environment
        ↓
Install Dependencies
        ↓
Create .env File
        ↓
Add Groq API Key
        ↓
Generate SQLite Database
        ↓
Test Database Tools
        ↓
Run RiskCopilot
        ↓
Investigate Transactions
```

---

# Security Notes

Never commit API keys to GitHub.

The following files should not contain publicly exposed secrets:

```text
.env
```

Always add `.env` to `.gitignore`.

If an API key is accidentally committed to Git history:

1. Revoke or rotate the exposed API key.
2. Remove the secret from Git history.
3. Create a new API key.
4. Update the local `.env` file.
5. Push the cleaned repository.

---

# Next Steps

Possible improvements for RiskCopilot include:

- Adding a web-based user interface
- Adding real-time transaction monitoring
- Adding a machine learning fraud detection model
- Adding more fraud investigation tools
- Adding authentication and user roles
- Adding transaction visualizations
- Deploying the application to the cloud
- Integrating additional LLM providers