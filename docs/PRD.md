# Product Requirements Document (PRD)

## 1. Project Name

UPI Risk Copilot

## 2. Project Overview

UPI Risk Copilot is an AI-powered fraud investigation assistant designed to analyze UPI transactions and identify potentially fraudulent activity.

The system uses a Large Language Model (LLM) with LangChain tools to retrieve transaction, user, merchant, and recent transaction activity from a SQLite database.

Based on the retrieved information, the AI analyzes potential fraud signals and provides a risk assessment and recommended action.

## 3. Problem Statement

Digital payment systems process a large number of transactions every day. Detecting suspicious transactions manually can be slow and difficult.

Fraud analysts need to examine multiple sources of information, including:

- Transaction details
- User spending behavior
- Device information
- Location information
- Merchant risk
- Transaction velocity
- KYC status

UPI Risk Copilot helps automate this investigation process by allowing an AI agent to retrieve relevant information and analyze potential fraud signals.

## 4. Target Users

The system is designed for:

- Fraud analysts
- Risk investigation teams
- Payment companies
- Fintech platforms
- Developers learning AI agents and LangChain

## 5. Core Features

### Transaction Investigation

The user can provide a transaction ID and the AI retrieves the transaction details from the database.

### User Profile Analysis

The system retrieves information such as:

- KYC status
- Account age
- Average transaction amount
- Registered device
- Home city

### Merchant Risk Analysis

The system evaluates merchant information including:

- Merchant category
- Chargeback rate
- Risk tier
- Onboarding age

### Transaction Velocity Analysis

The AI can retrieve recent transactions for a user to analyze recent activity and transaction patterns.

### Fraud Risk Assessment

The AI analyzes multiple fraud signals including:

- Amount spikes
- New devices
- Location mismatches
- High transaction velocity
- High-risk merchants
- Unverified KYC
- Multiple suspicious signals

## 6. Functional Requirements

The system must:

1. Store users, merchants, and transactions in a SQLite database.
2. Generate synthetic UPI transaction data.
3. Support fraudulent and legitimate transaction records.
4. Provide LangChain tools for retrieving database information.
5. Allow an AI agent to call the appropriate tools.
6. Analyze transaction risk using retrieved data.
7. Provide a risk score and verdict.

## 7. AI Output Format

The RiskCopilot should provide:

- Risk Score: Low, Medium, High, or Critical
- Verdict: Approve, Block, or Manual Review
- Reasoning: Three data-based reasons supporting the decision

## 8. Fraud Signals

The current dataset simulates the following fraud patterns:

- Amount spike
- Unknown device
- High-risk merchant
- Geographic mismatch
- High transaction velocity
- Multiple suspicious signals

## 9. Non-Functional Requirements

The system should:

- Use real database queries instead of guessing.
- Return clear and structured responses.
- Keep API keys outside the Git repository.
- Use environment variables for API credentials.
- Maintain modular project structure.

## 10. Current Technology Stack

- Python
- SQLite
- LangChain
- Groq
- Llama 3
- Faker
- python-dotenv

## 11. Success Criteria

The project is successful when:

- Synthetic transaction data is successfully generated.
- LangChain tools correctly retrieve database information.
- The AI agent can call tools automatically.
- The AI provides data-based fraud analysis.
- The project is properly documented and can be run locally.