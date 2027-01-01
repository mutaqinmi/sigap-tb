"""Clinical tool schemas contain no patient identifiers or writable parameters."""

from typing import Literal

from langchain_core.tools import tool

from .appointment import appointment_tools
from .medication import medication_tools
from .patient import patient_tools


@tool
def finish_review(outcome: Literal["review", "clarify", "follow_up"]) -> dict:
    """Stop gathering observations and suggest a human review outcome."""
    return {"tool": None, "outcome": outcome}


def clinical_tools(read):
    @tool
    def guidelines() -> dict:
        """Find active local guideline citations for the complaint topic."""
        return read("guidelines")

    return [*patient_tools(read), *medication_tools(read), *appointment_tools(read), guidelines]
