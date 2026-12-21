from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenAIClassifier, GoogleGenerativeAIEmbeddings
from core.agent.tool import command_line_tool
from dotenv import load_dotenv
load_dotenv()

tools = [command_line_tool]
SENSITIVE = {"command_line_tool"}

_base_conversational_llm = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        max_retries=1,
        timeout=15
).with_fallbacks(
    [
        ChatGoogleGenerativeAI(model="gemini-3.1-flash-lite", max_retries=1, timeout=15),
    ]
)

conversational_llm = _base_conversational_llm.bind_tools(tools)

reasoning_llm = ChatGoogleGenerativeAI(
        model="gemini-helium",
        max_retries=0,
        timeout=60
).with_fallbacks(
    [
        ChatGoogleGenerativeAI(model="gemini-3.8-flash", max_retries=0, timeout=30),
        ChatGoogleGenerativeAI(model="gemini-3.6-flash", max_retries=0, timeout=25),
        _base_conversational_llm
    ]
).bind_tools(tools)

decision_model = GoogleGenAIClassifier(
    model="gemini-decision-2"
)

embedding_model = GoogleGenerativeAIEmbeddings(
    model="gemini-embedding-2",
    task_type="RETRIEVAL_DOCUMENT",
    output_dimensionality=768
)