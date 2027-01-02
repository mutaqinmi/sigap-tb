"""Complaint assessment. Clinical decisions are deliberately outside the action set."""

import json
import os
import re
from typing import Literal, TypedDict

from core.agent.clinical_tools import STAFF, Read, check_access, read_tool
from core.agent.intake import IntakeSummary
from core.agent.tools import clinical_tools, finish_review
from langgraph.prebuilt import ToolNode
from core.services.complaints import SAFETY_MESSAGE, emergency, notify_staff
from core.services.events import audit
from core.services.visits import AppointmentProposal, apply_proposal
from fastapi import HTTPException
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from pydantic import BaseModel, ConfigDict, Field

MAX_READS = 5
MAX_PLANS = 3
CLARIFY = "Mohon jelaskan keluhan Anda dan kapan keluhan mulai dirasakan."
UNCERTAIN = "Informasi belum memadai untuk kesimpulan klinis. Mohon konfirmasi dengan petugas."
# These are search intents, not symptom classifications or clinical thresholds.
TOPICS = {
    "obat": ("prescriptions", "adherence"),
    "interaksi": ("interactions", "drug_information"),
    "jadwal": ("schedule",),
    "reschedule": ("schedule",),
    "jadwalkan": ("schedule",),
    "kunjungan": ("schedule",),
    "janji": ("schedule",),
    "laboratorium": ("lab_results",),
    "lab": ("lab_results",),
    "skrining": ("screenings",),
    "keluhan": ("complaints",),
    "pedoman": ("guidelines",),
    "resep": ("prescriptions",),
    "dosis": ("prescriptions",),
    "pemeriksaan": ("lab_results",),
    "kontrol": ("schedule",),
    "minum": ("adherence",),
}


LABELS = {
    "screenings": "skrining",
    "lab_results": "laporan final",
    "prescriptions": "resep aktif",
    "adherence": "konfirmasi obat",
    "complaints": "keluhan sebelumnya",
    "schedule": "kunjungan mendatang",
    "slots": "sesi dengan kuota tersedia",
}


def topics(text):
    tokens = set(re.findall(r"\w+", text.casefold()))
    return [word for word in TOPICS if word in tokens]


def visit_request(text):
    # A schedule inquiry alone is not a request to modify it.
    text = " ".join(text.casefold().split())
    if re.search(r"\b(obat|minum|dosis|resep)\b", text) and not re.search(
        r"\b(janji|kunjungan|kontrol|puskesmas|klinik|pengambilan|ambil)\b", text
    ):
        return None
    if re.search(
        r"\b(tidak|jangan|batal|gak|nggak)\s+(?:ingin |mau |perlu )?(?:buat|ubah|pindah|jadwal|reschedule|ganti|geser)",
        text,
    ):
        return None
    if re.search(
        r"\b(jadwal(?:kan)? ulang|reschedule|(?:ubah|ganti|pindah|geser)(?:kan)? (?:jadwal|janji))\b",
        text,
    ):
        return "move"
    if re.search(r"\b((?:buat(?:kan)?|minta|booking) (?:janji|jadwal)|jadwalkan)\b", text):
        return "book"
    return None


def acknowledgement(text):
    if emergency(text):
        return SAFETY_MESSAGE + " Keluhan diterima."
    question = "" if topics(text) else CLARIFY + " "
    return "Keluhan diterima. " + SAFETY_MESSAGE + " " + question + UNCERTAIN


class Choice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tool: Read | None
    outcome: Literal["continue", "clarify", "review", "follow_up"]


class Reference(BaseModel):
    chunk_id: str
    citation: str
    version: str
    page: int | None


class Assessment(BaseModel):
    intake: IntakeSummary | None = None
    outcome: Literal["emergency", "clarify", "review", "follow_up"]
    summary: str
    evidence: list[Reference] = Field(default_factory=list)
    tools: list[Read] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    question: str | None = None
    proposal: Literal["notify_health_worker", "book_visit", "move_visit"] | None = None
    appointment: AppointmentProposal | None = None
    alternatives: list[AppointmentProposal] = Field(default_factory=list)
    existing_visit_ids: list[str] = Field(default_factory=list)
    executed_visit_id: str | None = None

    def selected_appointment(self, session_id):
        for option in (self.appointment, *self.alternatives):
            if option and option.session_id == session_id:
                return option
        raise HTTPException(409, "Confirm an offered session")


class State(TypedDict, total=False):
    topics: list[str]
    emergency: bool
    facts: dict
    limitations: list[str]
    plans: int
    next_tool: Read | None
    outcome: str
    assessment: dict
    decision: str
    delivered: int
    visit_request: str | None
    executed_visit_id: str


def plan_model(data, tools):
    from core.agent.models import clinical_tool_call

    call = clinical_tool_call([*tools, finish_review], data)
    if call["name"] == finish_review.name:
        return finish_review.invoke(call["args"])
    if call["args"] or call["name"] not in {t.name for t in tools}:
        raise ValueError("Unexpected clinical tool or arguments")
    return Choice(tool=call["name"], outcome="continue")


def fallback(state):
    facts = state["facts"]
    wanted = [name for word in state["topics"] for name in TOPICS[word]]
    if "schedule" in facts and facts["schedule"].get("items") == []:
        wanted.append("slots")
    if state["topics"]:
        wanted.append("guidelines")
    for name in wanted:
        if name not in facts:
            return Choice(tool=name, outcome="continue")
    return Choice(tool=None, outcome="follow_up" if state["topics"] else "clarify")


def clinical_graph(db, actor, complaint, review, *, selected_session_id=None):
    periksa = complaint.proposal == "periksa"
    case_topics = topics(complaint.content)
    term = case_topics[0] if case_topics else ""
    tools = clinical_tools(lambda name: read_tool(db, actor, complaint, name, term))
    reader = ToolNode(tools, handle_tool_errors=False)

    def initialize(state):
        check_access(db, actor, complaint)
        return {
            "topics": case_topics,
            "visit_request": "book" if periksa else visit_request(complaint.content),
            "emergency": emergency(complaint.content)
            or (review.assessment or {}).get("outcome") == "emergency",
            "facts": {},
            "limitations": ["red_flag_rules_unavailable"],
            "plans": 0,
        }

    def safety(state):
        return {"outcome": "emergency" if state["emergency"] else "review"}

    def reason(state):
        facts = state["facts"]
        limits = list(state["limitations"])
        plans = state["plans"]
        choice = fallback(state)
        if len(facts) >= MAX_READS and choice.tool:
            return {"next_tool": None, "outcome": "review", "limitations": limits + ["read_limit"]}
        if not facts:
            choice = Choice(tool="patient_context", outcome="continue")
        elif state["visit_request"] and "schedule" not in facts:
            choice = Choice(tool="schedule", outcome="continue")
        elif state["visit_request"] and "slots" not in facts:
            choice = Choice(tool="slots", outcome="continue")
        elif periksa:
            # The Programer has requested a calendar check. No model may skip it.
            choice = Choice(tool=None, outcome="follow_up")
        elif (
            len(facts) < MAX_READS
            and os.getenv("CLINICAL_REASONING") == "1"
            and state["topics"]
            and plans < MAX_PLANS
            and "model_failure" not in limits
        ):
            plans += 1
            try:
                # No free-form patient text, document instructions, IDs or dates leave the service.
                data = {
                    "topics": state["topics"],
                    "observations": {
                        k: {
                            "count": len(v.get("items", v.get("references", []))),
                            "statuses": v.get("items")
                            if k in ("adherence", "complaints")
                            else None,
                            "unavailable": "unavailable" in v,
                        }
                        for k, v in facts.items()
                    },
                }
                candidate = Choice.model_validate(plan_model(data, tools))
                if (candidate.tool is None) == (
                    candidate.outcome == "continue"
                ) or candidate.tool in facts:
                    raise ValueError("Invalid or repeated plan")
                choice = candidate
            except Exception:  # noqa: BLE001 - provider failures must fail closed
                limits.append("model_failure")
            audit(
                db,
                actor,
                review,
                "clinical_plan",
                attempt=plans,
                fallback="model_failure" in limits,
                selected=choice.tool or choice.outcome,
            )
        return {
            "next_tool": choice.tool,
            "plans": plans,
            "outcome": choice.outcome,
            "limitations": limits,
        }

    def execute_read(state):
        name = state["next_tool"]
        try:
            with db.begin_nested():
                if name in ("interactions", "drug_information"):
                    result = read_tool(db, actor, complaint, name, term)
                else:
                    # One synchronous tool per graph step, never parallel database access.
                    messages = reader.invoke(
                        [{"type": "tool_call", "id": name, "name": name, "args": {}}]
                    )
                    result = json.loads(messages["messages"][0].content)
        except HTTPException:
            raise
        except Exception:  # noqa: BLE001 - isolate read failures at the tool boundary
            result = {"unavailable": "tool_failure"}
        limits = list(state["limitations"])
        if "unavailable" in result:
            limits.append(name + ":" + result["unavailable"])
        audit(
            db,
            actor,
            review,
            "clinical_read",
            tool=name,
            outcome=result.get("unavailable", "ok"),
            evidence=[r["chunk_id"] for r in result.get("references", [])],
        )
        return {"facts": {**state["facts"], name: result}, "limitations": limits}

    def assess(state):
        facts = state["facts"]
        outcome = state["outcome"]
        evidence = facts.get("guidelines", {}).get("references", [])
        if periksa:
            evidence = (review.assessment or {}).get("evidence", [])
        limits = list(state["limitations"])
        if not evidence:
            limits.append("no_evidence")
        subject = ", ".join(state["topics"]) or "belum teridentifikasi"
        counts = [
            f"{LABELS[name]} {len(data['items'])}"
            for name, data in facts.items()
            if "items" in data
        ]
        summary = f"Topik laporan: {subject}. " + (
            "Data yang ditinjau: " + ", ".join(counts) + ". " if counts else ""
        )
        if state["emergency"]:
            summary = "Pelapor menyebut keadaan darurat. " + SAFETY_MESSAGE
        else:
            if any("unavailable" in value for value in facts.values()):
                summary += "Sebagian data tidak tersedia. "
            summary += UNCERTAIN
        assessment = Assessment(
            outcome=outcome,
            summary=summary,
            intake=(review.assessment or {}).get("intake"),
            tools=list(facts),
            evidence=evidence,
            limitations=limits,
            question=CLARIFY if outcome == "clarify" else None,
        )
        return {"assessment": assessment.model_dump()}

    def policy(state):
        report = Assessment.model_validate(state["assessment"])
        request = state["visit_request"]
        if periksa and not state["emergency"]:
            report.summary = "Pemeriksaan lanjutan diminta oleh Programer."
        if request and not state["emergency"]:
            # Operational availability is established by the local calendar.
            visits = state["facts"].get("schedule", {}).get("items", [])
            slots = state["facts"].get("slots", {}).get("items", [])
            if (
                not slots
                or (not periksa and "interaksi" in state["topics"])
                or not state["facts"].get("patient_context", {}).get("has_facility")
                or any("unavailable" in item for item in state["facts"].values())
                or "model_failure" in report.limitations
                or report.outcome != "follow_up"
                or (not periksa and len(visits) != (1 if request == "move" else 0))
            ):
                report.limitations.append("manual_scheduling_required")
                if periksa and not slots and "items" in state["facts"].get("slots", {}):
                    report.summary += " Belum ada sesi dengan kuota tersedia yang sesuai."
                else:
                    report.summary += " Periksa jadwal bersama pasien sebelum membuat perubahan."
                if report.outcome == "follow_up":
                    report.outcome = "review"
            else:
                prior = visits[0] if request == "move" else {"kind": "follow_up"}
                report.appointment = AppointmentProposal(**prior, **slots[0])
                report.alternatives = [AppointmentProposal(**prior, **slot) for slot in slots[1:]]
                report.existing_visit_ids = [visit["visit_id"] for visit in visits]
                report.proposal = "move_visit" if request == "move" else "book_visit"
                report.summary += (
                    " Usulan memakai sesi tersedia paling awal. Konfirmasikan waktu dengan pasien."
                )
        elif report.outcome == "follow_up":
            if (
                not state["facts"].get("patient_context", {}).get("has_facility")
                or any("unavailable" in value for value in state["facts"].values())
                or "interaksi" in state["topics"]
                or not report.evidence
                or "model_failure" in report.limitations
            ):
                report.outcome = "review"
            else:
                report.proposal = "notify_health_worker"
        audit(
            db,
            actor,
            review,
            "clinical_assessment",
            outcome=report.outcome,
            proposal=report.proposal,
            limitations=report.limitations,
        )
        return {"assessment": report.model_dump(mode="json")}

    def approval(state):
        decision = interrupt({"action": state["assessment"]["proposal"]})
        if decision not in ("approve", "reject"):
            raise ValueError("Unknown decision")
        return {"decision": decision}

    def execute(state):
        patient = check_access(db, actor, complaint)
        report = Assessment.model_validate(state["assessment"])
        if report.proposal in ("book_visit", "move_visit") and report.appointment:
            # Only execute an option that was part of this interrupted review.
            plan = report.selected_appointment(selected_session_id)
            visit_id = apply_proposal(db, actor, patient, plan)
            return {"executed_visit_id": str(visit_id)}
        if actor.role not in STAFF or report.proposal != "notify_health_worker":
            raise HTTPException(403, "Not permitted")
        count = notify_staff(db, patient, complaint, "complaint_follow_up_requested")
        if not count:
            raise HTTPException(409, "No active recipients")
        return {"delivered": count}

    graph = StateGraph(State)
    for node in (initialize, safety, reason, execute_read, assess, policy, approval, execute):
        graph.add_node(node)
    graph.add_edge(START, "initialize")
    graph.add_edge("initialize", "safety")
    graph.add_conditional_edges("safety", lambda s: "assess" if s["emergency"] else "reason")
    graph.add_conditional_edges("reason", lambda s: "execute_read" if s["next_tool"] else "assess")
    graph.add_edge("execute_read", "reason")
    graph.add_edge("assess", "policy")
    graph.add_conditional_edges(
        "policy", lambda s: "approval" if s["assessment"]["proposal"] else END
    )
    graph.add_conditional_edges(
        "approval", lambda s: "execute" if s["decision"] == "approve" else END
    )
    graph.add_edge("execute", END)
    return graph
