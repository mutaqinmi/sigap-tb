from langchain_google_genai import ChatGoogleGenerativeAI
from apps.api.app.core.agent.tool import command_line_tool
from dotenv import load_dotenv
load_dotenv()

tools = [command_line_tool]
SENSITIVE = {"command_line_tool"}

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite").bind_tools(tools)