import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage

load_dotenv()

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.1,
    api_key=os.getenv("GROQ_API_KEY")
)

system_prompt = SystemMessage(content="""
You are RiskCopilot, a senior AI fraud analyst at a major Indian payment platform.
Your job is to be brutally honest, analytical, and concise.
Never guess. If you don't have data, say so.
""")

user_prompt = HumanMessage(content="A user just made a ₹45,000 UPI transaction at 3:00 AM to a new merchant. Is this risky? give me 3 bullet points on why.")

response = llm.invoke([system_prompt, user_prompt])
print("RISK COPILOT SAYS:\n")
print(response.content)
