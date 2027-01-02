# Clinical support agent

## Patient conversation and handoff

Asisten Keluhan uses the LangGraph workflow in `app/core/agent/intake.py`.
The web client sets `conversational: true` on complaint chat requests.
A greeting or a clarification returns a reply without a complaint ID. A completed
report stores the patient's messages, the summary and verified excerpts in the
same transaction as the staff inbox event. Related updates can amend a report awaiting staff review.
An explicit emergency bypasses Gemini. If generation fails, the patient can type
`kirim keluhan` to send the draft verbatim. No appointment is booked by chat.

With CLINICAL_REASONING=1, Gemini receives the current message, unanswered
conversation context and excerpts from active documents. Basic masking covers
the recorded patient name, email-like strings and long numbers. Free text may
still identify a patient. Use synthetic messages for development. The model has
no browser or external search tool. Indonesian PNPK and Juknis documents take
priority. The API accepts quotes only when found in retrieved text and attaches
citation metadata from the database. A match verifies the quote, not its
applicability. The staff detail page checks stored references against currently
active documents. If none remain, it searches PostgreSQL locally using
complaint keywords, including English equivalents for common Indonesian terms.
It displays related citations separately from verified quotes. Opening the
page makes no Gemini calls. The page distinguishes an empty index, inactive
documents, no match and a retrieval failure.

Keep the existing patient acknowledgement and inbox transaction. Give staff a
separate review identifier for each complaint, even on a shared chat thread.
A durable work queue decouples model latency from patient safety. Use constrained
tool selection, evidence lookup, structured non-diagnostic assessment, policy
validation and a real LangGraph interrupt. A review can request a staff inbox notification, a new visit or a change to an existing visit. Clinical decisions stay in existing
authorized workflows. No automatic diagnosis, prescription, triage, treatment
changes, lab approval, appointment booking or completed follow-up.

## Graph and state

```mermaid
flowchart TD
  A[Chat or manual complaint] --> B[Store complaint, queue review, notify staff]
  B --> C[Immediate acknowledgement and safety guidance]
  B --> D[Worker claims one review]
  D --> I[Initialize patient context]
  I --> S{Explicit emergency declaration?}
  S -->|Yes| M[Structured assessment]
  S -->|No| R{Select next read or finish}
  R -->|Missing context and budget| T[Run one authorized read]
  T --> R
  R -->|Clarify, review, propose or stop| M
  M --> P{Deterministic policy}
  P -->|No permitted action| E[Staff review or clarification]
  P -->|Notification or appointment proposal| H[Interrupt and persist proposal]
  H --> V{Staff decision and current case valid?}
  V -->|Stale or forbidden| X[No action]
  V -->|Reject| J[Record rejection]
  V -->|Approve and evidence unchanged| N[Execute approved action and notify]
  N --> F[Commit outcome and audit]
  J --> F
```

The complaint graph lives in `app/core/agent/clinical.py`. It uses synchronous
nodes and one SQLAlchemy unit of work. Actor, complaint, session and review are
bound by the service. The model cannot choose patient IDs, SQL, recipients or
writes.

| Node | State and behavior |
| --- | --- |
| initialize, safety | Recheck patient access. Derive fixed Indonesian topic tokens and explicit emergency wording. This is a language cue, with no symptom-based clinical classification. |
| reason | `Choice` selects one allowed read or an outcome. At most three planner decisions, five distinct read calls and 24 graph steps. Repeated, malformed and unauthorized selections disable the model for that run. |
| execute_read | Add a bounded result to `facts`. Each read uses a savepoint and checks access. Tool errors add a limitation. Authorization errors stop the run. |
| assess | `Assessment` records a factual summary, tools, limitations, reference IDs and optional clarification. Counts describe only the rows inspected. No answer infers a missed dose from a missing record. |
| policy | Staff notification proposals require active references. Operational appointment proposals use the local calendar. Missing facility, interaction questions, unavailable tools and failed model plans block execution. A match can support a request for human attention. It never authorizes a clinical recommendation. |
| approval, execute | Pause via LangGraph interrupt. After resume validation, only approval can send the notification or change an appointment. Rejection records the decision. Neither path sets triage or changes complaint status. |

Topic routing always checks context first except on emergency. A schedule inquiry
can lead to a slot search when there is no future appointment. Medication topics
can lead to prescriptions and confirmation history. Unknown topics ask for
clarification. If enabled, the reasoning model can select a different read or
finish early based on prior observations. The offline planner is bounded and
deterministic. Staff can inspect the original patient messages alongside the summary.

## Tools and service mapping

The worker binds the read-only LangChain tools from `app/core/agent/tools/`
and `finish_review` to Gemini with `bind_tools`. Each turn accepts one tool
selection. LangGraph runs a single scoped read through `ToolNode`, with the
patient, actor and database supplied by the application. Drug information and
interaction data remain unavailable. No booking or notification write is
exposed to the model. Existing
routes which contain inline SQL are never called over HTTP. The agent selects
limited projections with the same mapped entities instead of returning full
clinical records to the model.

| Proposed capability | Implementation and limit |
| --- | --- |
| Patient context | `patient_context` calls `patient_access.get_accessible_patient` and checks the facility link. |
| Screening history | `screenings` reads up to five recent PatientScreening timestamps. |
| Lab results | `lab_results` reads final TestReport dates only. No unapproved findings or raw result interpretation. |
| Active prescriptions | `prescriptions` reads active Treatment and current, non-discontinued Prescription end dates in Jakarta time. |
| Adherence | `adherence` reads five recent MedicationIntakeConfirmation statuses joined to MedicationSchedule. |
| Complaint history | `complaints` reads up to five prior case statuses, excluding this report. |
| Schedule | `schedule` checks scheduled visits in open future ClinicSessions. |
| Clinic slots | `slots` selects up to ten future local sessions with capacity, excluding overlapping patient visits. Approval rechecks the selected session. |
| TB references | `guidelines` searches complaint keywords with the first recognized topic as a fallback via the same retriever used by the guideline endpoint. Results include active chunk ID, citation, version and page when known. |
| Drug information and interactions | `drug_information` and `interactions` explicitly return unavailable. A medication catalog cannot validate interactions. |
| Red flags | `services.complaints.emergency` recognizes explicit declarations only. Validated red-flag rules are unavailable. Explicit emergency messages receive safety guidance without waiting for the worker. |
| Create summary, propose follow-up | The assess and policy nodes generate the structured staff review. Only the worker persists it. |
| Propose appointment | Programer can approve an explicit booking or rescheduling request from the existing complaint review card. |
| Notify health worker | `services.complaints.notify_staff` sends the ordinary intake event immediately and a distinct follow-up event only after approval. No external delivery. |

## Appointment requests in complaint review

Explicit Indonesian requests such as `buat janji kontrol` and `ubah jadwal kunjungan`
trigger schedule and slot reads. A schedule inquiry alone cannot book a visit.
A patient request for a new visit requires no upcoming local visit. A move
requires exactly one. When Programer explicitly selects Perlu periksa, an
additional non-overlapping visit is allowed with a warning. If there are no
eligible sessions, Programer can create a session and retry from the complaint.
The earliest eligible session is a suggestion. Free-form date preferences are
not parsed. Programer must confirm the displayed WIB times with the patient.
Medical guidance is never inferred from a calendar. No eligible session or an
ambiguous visit requires manual scheduling. Data Kesehatan remains unchanged.

The proposal includes the target session ID, version, start and end. A move
includes the original visit ID, version, kind and time range. The existing
review card displays the times. For approval, send `expected_session_id` on
`POST /agent/resume` using the session ID from the suggested appointment
or one of `agent_review.assessment.alternatives`.
Rejection requires no target. The server takes all other values from the locked
proposal. Only Programer can decide appointment proposals. The visit, review,
audit and patient inbox change commit together. A move preserves the original
visit ID and kind. Fetch the review again for `executed_visit_id`. A 409
requires checking the current schedule. No alternative time is booked silently.

Staff follow-up remains an inbox request. See [deferred monitoring and PWA work](../../TODO.md).

## Event mapping

| Event | Current handling |
| --- | --- |
| Chat or manual complaint | Active. Intake inserts a unique ClinicalReview and complaint notifications in the same transaction. Explicit emergency wording selects a dedicated inbox event. Simulation never enqueues a case. |
| New lab result | No agent call. Staff review is authoritative and existing final publication notifications stay deterministic. Finalized report context is available on demand. |
| Missing medication confirmation | Existing reminders remain deterministic. No scheduler or validated lateness and reconciliation policy exists. Do not classify missing confirmations as missed doses. |
| Missed appointment | Existing booking and explicit visit states remain authoritative. No inference from elapsed time. A validated no-show event and follow-up policy are required before automation. |
| Completed clinical follow-up | Existing staff mutation changes complaint state and invalidates pending proposals. No recursive agent invocation. A separate summary job would need a defined consumer and approval policy. |

Only intake creates jobs. Review decisions, notification reads and staff actions
cannot enqueue new reviews. PostgreSQL row locks with SKIP LOCKED allow multiple
workers. The queue scans every five seconds when idle. A worker holds the job
lock while planning and locks the case only for its final check. A crash before
commit rolls back the job so another worker can recompute it. Caught processing
failures end in failed or stale with a sanitized audit category. The staff inbox
is independently available. There is no automatic retry of a failed job.

## API and recovery

GET `/api/v1/agent/complaint-history?patient_id=UUID` returns the newest 40
exchanges across the owner's real complaint threads for that patient. Each
page is chronological. Pass the response's `before` cursor to load an older
page. The optional `limit` is between 1 and 100. The web client uses `active_only=true` to display only the current conversation, including on upward scroll.
Archived exchanges remain available to the same owner through the unfiltered API.

**Keluhan baru** calls `POST /api/v1/agent/threads/{thread_id}/close` with
`expected_version` from the active page. The web client confirms before
abandoning a draft. A closed chat has no active checkpoint. Its submitted
complaint and any pending Programer review remain intact. A stale version
returns 409. The next message creates a thread.

After a non-emergency handoff the assistant asks “Ada keluhan lain?”.
A standalone “Tidak” or “Sudah” directly after that prompt ends the chat
without a model call or another complaint. The reply sets `chat_closed`.
An answer to a clarification does not end a draft.

Migration `c21db4f09e37` adds `agent_messages` and a single active draft or
submitted thread per owner and patient. Each accepted turn persists the
message and reply together. Legacy checkpoints contain at most 24 exchanges
each. The importer preserves their order and uses the thread creation time
because individual turn timestamps were unavailable. A downgrade removes
the timeline. Back up before migrating. Apply the migration before deploying
the new API and web client together.

A conversational POST returns `turn_id` and the current `thread_id`. Clients
must adopt the returned thread when the server switches sessions. A stale
thread or duplicate key returns 409. Reload history before retrying. Starting
a message with `Keluhan baru` explicitly starts a separate complaint. Prior
draft messages remain visible in history. The existing SQL transaction also
persists the LangGraph draft checkpoint. The graph's 24-turn intake limit
applies to a single draft and does not truncate the timeline.

With reasoning enabled, Gemini may see up to the last 4,000 characters of
the current unreviewed report after basic masking to distinguish a follow-up
from a new complaint. An explicit new complaint skips that context. A
follow-up appends the patient's words, updates the summary, invalidates any
pending proposal, requeues the review and marks the original pending notice
unread. A different topic starts a separate session. After staff decide,
approve or reject, the next message rotates to a fresh thread. Emergency
reports are kept separate from subsequent updates.


POST `/api/v1/complaints/{id}/decision` accepts Programer actions `periksa`
and `darurat`. The first records follow-up and the second marks an emergency.

Confirming **Perlu periksa** runs the calendar branch in the request transaction.
It checks facility context, upcoming appointments and available sessions via
LangGraph. Those reads are mandatory and need no Gemini call or worker. The
Programer sees the earliest eligible time in WIB and can approve or reject
the exact proposal. No appointment is reserved before approval. Approval
rechecks capacity and patient conflicts and creates a patient inbox event
for a linked account. Existing visits, missing slots or failed calendar reads
require manual scheduling. Emergency reports bypass ordinary scheduling.

An outstanding appointment proposal must be reviewed first. A new check
supersedes an unapproved staff notification and invalidates its action ID.
An older queued `periksa` decision can be recovered by the worker or by
**Muat ulang** on the review card. A second submission after planning returns
409. The existing complaint and clinical review tables hold the decision and
checkpoint. No additional migration is required.
Existing manual clients and the legacy triage endpoint remain supported.

Staff list and detail include an optional `intake`. OpenAPI and the web types include
`ComplaintRead.agent_review` on staff detail. Patient and caregiver views omit it.
The web application exposes it under Programer → Keluhan → Detail Keluhan.
Use Muat ulang if the job is queued. Review pending appointment proposals before recording follow-up. Marking an emergency invalidates a pending proposal.

1. Create a complaint thread and POST to `/api/v1/agent/chat` with an
   Idempotency-Key per turn and `conversational: true`, or POST to `/api/v1/complaints`. Manual clients should also
   send a key. Reuse by the same reporter returns 409. Without a manual key,
   separate manual submissions are distinct complaints.
2. Fetch `GET /api/v1/complaints/{id}` as the facility's programer or doctor.
   Use the nested review thread ID, never the patient's chat thread ID.
3. Send `thread_id`, `action_id`, `expected_version` from review.version and
   `decision` of approve or reject to `POST /api/v1/agent/resume`.
   Reviews expire after 24 hours or when the original or proposed appointment starts, whichever comes first. The original staff guideline
   lookup still uses its own owner-scoped thread and ten-minute window.

`checkpoints.py` builds an invocation-local LangGraph saver and saves its latest
root checkpoint, metadata and pending interrupt writes with the SQL transaction.
Each request restores a fresh saver. No global memory store, pickle fallback or
separate database commit is required. Progress before a committed interrupt
can be recomputed. This snapshot format targets the pinned LangGraph version
and root graphs only. Test pending snapshots before changing the graph or codec.
Completed clinical checkpoints are discarded. Treat database snapshots, prior
chat history and assessment rows as sensitive. Restrict database access, protect
backups and establish retention and cleanup for expired snapshots before rollout.

Resume locks the review, checks role, session, facility, patient relationship,
original reporter, complaint status and timestamp, expiry, action and version.
Approval rereads selected projections and references. Changes fail closed.
A stale response requires manual staff handling. The decision, notification,
version advancement and audit commit together. Replays return 409. Notification
uniqueness gives a second safeguard per recipient, event and complaint.
Audit rows contain tool names, outcomes, chunk IDs, action IDs and decisions.
They exclude chat text, clinical values, model prompts and retrieved paragraphs.

## Local setup

Run from `apps/api` with DATABASE_URL and JWT_SECRET_KEY configured. Back up
the deployment database and check that the vector extension is available.
The migration adds nullable vectors and pages to the existing document schema,
a thread checkpoint column and clinical_reviews. PostgreSQL must allow CREATE
EXTENSION vector or have it installed already.

```sh
uv sync --frozen
uv run alembic upgrade head
uv run alembic check
uv run python scripts/clinical_worker.py
```

Run the API separately as usual. Docker Compose includes the clinical-worker
service. Run migrations before starting the updated services. For one job,
use `uv run python scripts/clinical_worker.py --once`.

The complaint worker defaults to local planning and text retrieval.
Set CLINICAL_REASONING=1 and GOOGLE_API_KEY to use structured Gemini planning
after authorizing the data flow. The planner receives topic labels, result counts,
availability flags and limited status values. Patient messages, IDs, dates and
document bodies are excluded. The original general and guideline chat routes
use the external classifier and routed conversational or reasoning models with
the current user question. They use controlled response categories. Staff lookup
requires approval before search and returns citations. Free-form generated
medical advice is disabled. Model availability and credentials were not verified
against a live provider.

## Evidence lifecycle and open blockers

```sh
uv run python scripts/ingest_guidelines.py data/raw/pnpk_tb.pdf --title "PNPK TB" --version REVIEW_VERSION
```

Supply the actual reviewed edition identifier. The example does not certify
the included PDF. Import is atomic per file and version, rejects empty or
duplicate editions and creates inactive documents. After verifying provenance,
currency, citations and extraction, an authorized database maintainer must
set the reviewed document's is_active flag and retire superseded editions.
No supplied PDFs were activated. Existing active rows must also be reviewed.

PostgreSQL full-text search runs first. Optional `--vectors` sends document
chunks to the configured embedding provider. CLINICAL_VECTOR_SEARCH=1 enables
query embeddings on a lexical miss when active embeddings exist. Both use gemini-embedding-2 and 768
dimensions with separate document and query tasks. Direct guideline questions
can reach the embedding provider when enabled. A vector rank is not medical
evidence of applicability. Reviewers must check the original sources. No
validated interaction database, symptom rule set, clinical recommendation
engine or emergency dispatch integration is installed.

## Verification

Run only against an empty migrated disposable database.

```sh
PYTHONPATH=app API_TEST_DATABASE_URL="$DATABASE_URL" uv run python -m unittest discover -v
uv run python scripts/export_openapi.py
cd ../web
bun run api:generate
bun run check
bun run test
bun run build
```

Tests use synthetic patients, documents, model decisions and vectors. They
exercise real PostgreSQL queries, graph interrupts, fresh-session recovery,
authorization, stale state, withdrawal of evidence, bounded reads, failed tools,
model failures, rejection and duplicate decisions. A separate production
Chromium check submitted a complaint, stopped FastAPI, ran a one-shot worker,
restarted FastAPI, displayed a fixture reference and approved the follow-up.
This verifies orchestration only. No clinical performance was evaluated.

A separate concurrency check used two independent PostgreSQL sessions for
one job, then two simultaneous approvals. One worker claimed the job. One
approval committed, the other returned 409, and a single eligible recipient
received one follow-up notification. Upgrade, downgrade and re-upgrade of
b51071ce20fd succeeded on a disposable pgvector database. Alembic reported
no outstanding schema changes.
