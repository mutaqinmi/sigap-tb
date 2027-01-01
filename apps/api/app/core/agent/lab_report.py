"""Prepare a factual lab draft for human review without inferring a diagnosis."""

import re
from io import BytesIO
from typing import TypedDict

from pypdf import PdfReader

from langgraph.graph import END, START, StateGraph


class Draft(TypedDict, total=False):
    method: str
    result: str
    indication: str
    quantity: str
    resistance: str
    instrument: list[str]
    lines: list[str]
    content: str


def observations(state: Draft):
    lines = [f"{state['method']}: {state['result']}", f"MTB: {state['indication']}"]
    if state["quantity"]:
        lines.append("Kuantitas: " + state["quantity"])
    if state["resistance"]:
        lines.append("Resistensi rifampisin: " + state["resistance"])
    return {"lines": lines}


# Only copy complete, known result lines. Never include arbitrary PDF text or
# use the attachment to overwrite the laboratory worker's structured entry.
RESULT_LINE = re.compile(
    r"(?:MTB|RIF RESISTANCE|RIFAMPICIN RESISTANCE)[: ]+"
    r"(?:NOT DETECTED|DETECTED(?: (?:TRACE|VERY LOW|LOW|MEDIUM|HIGH))?"
    r"|INDETERMINATE|INVALID|ERROR|NO RESULT)"
)


def instrument_observations(pdf: bytes) -> list[str]:
    try:
        reader = PdfReader(BytesIO(pdf), strict=True)
        if len(reader.pages) != 1:
            return []
        lines = [" ".join(line.upper().split()) for line in reader.pages[0].extract_text().splitlines()]
    except Exception:
        return []
    return [line for line in lines if RESULT_LINE.fullmatch(line)]


def compare_source(state: Draft):
    if not state["instrument"]:
        return {}
    return {"lines": state["lines"] + ["Verifikasi PDF: " + " · ".join(state["instrument"])]}


def for_review(state: Draft):
    return {"content": "\n".join(state["lines"])}


graph = StateGraph(Draft)
graph.add_sequence([observations, compare_source, for_review])
graph.add_edge(START, "observations")
graph.add_edge("for_review", END)
workflow = graph.compile()


def draft_report(result, pdf: bytes | None = None) -> str:
    return workflow.invoke({
        "instrument": (
            instrument_observations(pdf) or ["Periksa lampiran secara manual"]
            if pdf else []
        ),
        "method": result.method.value.upper(),
        "result": result.result.value.replace("_", " "),
        "indication": result.mycobacterium_tuberculosis_indication.value,
        "quantity": result.quantity.value.replace("_", " ") if result.quantity else "",
        "resistance": result.rifampicin_resistance.value if result.rifampicin_resistance else "",
    })["content"]
