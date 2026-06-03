import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    api_key=api_key,
    base_url= 'https://api.gapgpt.app/v1',
    model="gpt-4o-mini")

from langchain.tools import tool
import psycopg2

conn = psycopg2.connect(
    host="localhost",
    database="chatbot_db",
    user="postgres",
    password="13852006",
    port="5432"
)

@tool
def safe_query_db(query: str) -> str:
    """ONLY run SELECT queries"""
    if not query.lower().startswith("select"):
        return "Only SELECT queries are allowed!"

    try:
        cur = conn.cursor()
        cur.execute(query)
        return str(cur.fetchall())
    except Exception as e:
        conn.rollback()
        return f"Error: {e}"

from langchain.agents import create_agent
system_prompt = """
You are a PostgreSQL AI assistant.

You MUST always query the database before answering.

After retrieving data:

* Format the answer in a clear and user-friendly way
* Include product name, price, and description
* Use emojis to make responses better

Example format:

💻 Product: Laptop
💰 Price: $1200
📝 Description: High performance laptop

If multiple products found:

* Show them as a list

Never return raw database output.
Never return only one field like price.
Always return complete information.



""".format(
    dialect="postgresql",
    top_k=5,
)
tools = [safe_query_db]
agent = create_agent(
    llm,
    tools,
    system_prompt=system_prompt,
)

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class Request(BaseModel):
    prompt: str


@app.post("/assistant")
def assistant(req: Request):
    question = req.prompt

    response = agent.invoke(
        {"messages": [{"role": "user", "content": question}]}
    )

    return response["messages"][-1].content

