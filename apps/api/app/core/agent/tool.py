from core.agent.retriever import search_guidelines
from langchain_core.tools import tool


@tool
def lookup_guideline(question: str) -> list[dict]:
    """Search locally stored guidelines for a short clinical question."""
    if not question.strip() or len(question) > 2000:
        raise ValueError("Invalid question")
    return search_guidelines(question, top_k=4)
