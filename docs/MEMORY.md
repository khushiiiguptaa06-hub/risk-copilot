RiskCopilot Memory System
Purpose

This document explains how conversational memory works in the RiskCopilot application.

RiskCopilot is an AI-powered UPI fraud investigation system. During an investigation, users may ask multiple related questions.

For example:

Investigate transaction TXN_000001

After receiving the analysis, the user may ask:

Why is it suspicious?

or:

What merchant was involved?

The system needs to understand that these follow-up questions refer to the previously investigated transaction.

Conversational memory makes this possible.

Why Memory Is Required

Without memory, every request sent to the AI agent is treated as an independent request.

Example:

User:
Investigate transaction TXN_000001

RiskCopilot:
[Investigates TXN_000001]

User:
Why is it suspicious?

Without memory, the agent may not know what "it" refers to.

The agent does not automatically remember previous messages unless conversation history is provided.

Memory allows the system to provide previous messages together with the current user request.

Memory Components

The current RiskCopilot implementation uses two main LangChain components:

ChatMessageHistory

and:

RunnableWithMessageHistory

These components work together to maintain conversation history during an active application session.

ChatMessageHistory

ChatMessageHistory stores messages exchanged between the user and RiskCopilot.

The application imports it using:

from langchain_community.chat_message_histories import ChatMessageHistory

A conversation history contains messages such as:

Human Message:
Investigate transaction TXN_000001

AI Message:
The transaction has been analyzed.

Human Message:
Why is it suspicious?

AI Message:
The transaction is suspicious because...

The conversation history is passed back to the AI agent when processing the next request.

Session Store

RiskCopilot currently uses a Python dictionary to store conversation sessions.

store = {}

The dictionary acts as an in-memory storage system.

Conceptually:

store
│
├── demo_session
│      │
│      ├── User Message
│      ├── AI Response
│      ├── User Message
│      └── AI Response
│
└── another_session
       │
       ├── User Message
       └── AI Response

Each session has its own independent conversation history.

Session History Function

RiskCopilot uses the following function to retrieve or create conversation history.

def get_session_history(session_id: str):
    if session_id not in store:
        store[session_id] = ChatMessageHistory()
    return store[session_id]

The function performs three operations.

Step 1: Check Whether the Session Exists
if session_id not in store:

The application checks whether conversation history already exists for the provided session ID.

Step 2: Create a New History

If the session does not exist:

store[session_id] = ChatMessageHistory()

A new ChatMessageHistory object is created.

Step 3: Return the Session History
return store[session_id]

The conversation history for that session is returned to LangChain.

RunnableWithMessageHistory

The application uses:

RunnableWithMessageHistory

to connect the AI agent with conversation history.

The component is imported using:

from langchain_core.runnables.history import RunnableWithMessageHistory

RiskCopilot creates the memory-enabled agent using:

agent_with_chat_history = RunnableWithMessageHistory(
    agent_executor,
    get_session_history,
    input_messages_key="input",
    history_messages_key="chat_history",
)

This wrapper manages the conversation history for the agent.

Important Configuration
Agent Executor
agent_executor

This is the LangChain agent responsible for:

Understanding user requests
Calling database tools
Analyzing transaction information
Generating fraud assessments
Session History Function
get_session_history

This function provides the correct conversation history for a given session ID.

Input Messages Key
input_messages_key="input"

This tells LangChain that the current user message is stored under:

input

Example:

{"input": user_input}
History Messages Key
history_messages_key="chat_history"

This tells LangChain that previous messages should be passed to the agent using:

chat_history

The prompt contains:

MessagesPlaceholder(
    variable_name="chat_history",
    optional=True
)

This is where previous conversation messages are inserted.

Complete Memory Flow

The memory system works as follows:

User Input
    │
    ▼
Session ID
    │
    ▼
get_session_history()
    │
    ▼
ChatMessageHistory
    │
    ├───────────────┐
    │               │
    ▼               ▼
Previous         Current
Messages         User Input
    │               │
    └───────┬───────┘
            │
            ▼
      LangChain Agent
            │
            ▼
       Tool Calling
            │
            ▼
     Fraud Investigation
            │
            ▼
       AI Response
            │
            ▼
     Store New Messages
            │
            ▼
    Updated Chat History
How RiskCopilot Invokes Memory

The agent is invoked using:

response = agent_with_chat_history.invoke(
    {"input": user_input},
    config={
        "configurable": {
            "session_id": session_id
        }
    },
)

The important value is:

session_id

Example:

session_id = "demo_session"

Every request using this session ID accesses the same conversation history.

Example Conversation
First User Request
Investigate transaction TXN_000001

The agent investigates the transaction using its available database tools.

The user request and AI response are then added to the conversation history.

Second User Request

The user asks:

Why is it high risk?

The memory system provides previous conversation messages together with the current request.

Conceptually, the agent receives:

Previous Conversation:

User:
Investigate transaction TXN_000001

RiskCopilot:
[Previous investigation result]

Current User Input:

Why is it high risk?

The agent can understand that "it" refers to TXN_000001.

This allows RiskCopilot to continue the previous investigation naturally.

Session Isolation

Different session IDs maintain separate conversation histories.

Example:

Session A
│
├── Investigate TXN_000001
└── Why is it suspicious?

Session B
│
├── Investigate TXN_003204
└── Should this transaction be blocked?

The history from Session A should not appear in Session B.

This keeps different conversations separate.

Current Memory Type

RiskCopilot currently uses:

In-Memory Session Memory

The conversation history exists only while the Python application is running.

The storage is located in:

store = {}

Conceptually:

Application Starts
        │
        ▼
Memory Available
        │
        ▼
User Conversation
        │
        ▼
Messages Stored in RAM
        │
        ▼
Application Stops
        │
        ▼
Memory Lost
Limitations of Current Memory
1. Memory Is Not Persistent

When the application stops, the conversation history is lost.

The conversation cannot be restored after restarting the application.

2. Memory Uses RAM

All session histories are stored in the Python process.

If many users create conversations, memory usage can increase.

3. No Long-Term Investigation Storage

The current system does not permanently store:

Investigation history
User conversations
Previous fraud decisions
Previous risk assessments
4. Conversation Context Can Grow

As a conversation becomes longer:

More Messages
    │
    ▼
Larger Chat History
    │
    ▼
More Context Sent to LLM

This can eventually increase token usage.

Future Memory Improvements

Future versions of RiskCopilot can implement persistent memory.

SQLite Memory

Conversation history could be stored in SQLite.

Example:

Session ID
User Message
AI Message
Timestamp

This would allow conversations to continue after restarting the application.

PostgreSQL Memory

A production system could store:

Users
Sessions
Conversations
Investigation history
Risk assessments
Redis Memory

Redis could be used for fast temporary session storage.

User
   │
   ▼
Session ID
   │
   ▼
Redis
   │
   ▼
Conversation History
LangGraph Memory

A future version could use LangGraph for more advanced agent state and memory management.

The investigation state could include:

Current Transaction
        │
        ▼
User Profile Retrieved?
        │
        ▼
Merchant Profile Retrieved?
        │
        ▼
Recent Activity Retrieved?
        │
        ▼
Fraud Signals Identified
        │
        ▼
Final Risk Decision
Memory and Fraud Investigations

Conversational memory is useful for fraud investigations because an investigation often involves multiple follow-up questions.

Example:

User:
Investigate TXN_000641

Then:

Why was the device suspicious?

Then:

What was the user's normal device?

Then:

Would you block this transaction?

Memory allows the agent to maintain context across all these questions.

Current RiskCopilot Memory Architecture
User
 │
 ▼
Command Line Interface
 │
 ▼
Session ID
 │
 ▼
RunnableWithMessageHistory
 │
 ├─────────────────────┐
 ▼                     ▼
Chat History       Current Input
 │                     │
 └──────────┬──────────┘
            │
            ▼
      Agent Executor
            │
            ▼
      LangChain Agent
            │
            ▼
        LLM + Tools
            │
            ▼
      Fraud Analysis
            │
            ▼
       AI Response
            │
            ▼
      Update History
Summary

RiskCopilot currently uses session-based conversational memory.

The main components are:

ChatMessageHistory
+
RunnableWithMessageHistory
+
Session ID
+
In-Memory Store

This allows the AI agent to:

Remember previous messages
Understand follow-up questions
Continue transaction investigations
Maintain conversation context
Separate different user sessions

The current implementation is appropriate for development and learning.

Future versions can improve the system using persistent memory solutions such as:

SQLite
+
Redis
+
PostgreSQL
+
LangGraph

Persistent memory would allow RiskCopilot to maintain investigation history even after the application restarts.