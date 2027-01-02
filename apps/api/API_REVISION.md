# SIGAP-TB API revision

## Inventory

The supplied route map assumed 50 operations on 43 paths. FastAPI originally exposed 51 operations on 42 paths. The repository already had patient CRUD with soft deletion, QR-based specimen lookup, and scan and recollection under `/specimens`. It lacked the caregiver routes, PNG endpoint and registered root described in the baseline. The role dependencies were comparing an ORM user with a username. No API tests or tracked OpenAPI export were present.

The generated [OpenAPI contract](openapi.json) now has 98 operations on 82 paths under `/api/v1`. It covers the 50 retained or revised operations and all 42 P0 additions. It also includes three compatibility operations, complaint chat history, chat closure and the Programer decision endpoint.

- `POST /specimens/scan` and `POST /specimens/{specimen_id}/recollection` share the handlers under `/sample-intake`. Either a UUID or an existing label works for detail, eligibility and QR lookup.
- `DELETE /patients/{patient_id}` remains a facility-scoped soft archive for programers.
- Logout uses POST only. The web profile actions revoke the API cookie and clear local cookies. The web patient list reads paginated arrays and searches medical record numbers and public codes without exposing NIK.
- The 12 general P1 operations remain outside this revision. The patient complaint timeline is scoped to the signed-in user and linked patient. These cover refresh, specimen metadata edits and individual dispatch, batch detail, change-request inbox, complaint resolution, thread listing and message history, agent jobs, bulk read, reference data and health.

## Deployment and verification

Run from `apps/api` with the repository's Python 3.14 environment. Configure `DATABASE_URL` and `JWT_SECRET_KEY`. Use a disposable PostgreSQL database for tests. No model key is needed for contract generation or the test suite.

```sh
uv sync --frozen
uv run alembic upgrade head
uv run alembic check
uv run python scripts/export_openapi.py
API_TEST_DATABASE_URL="$DATABASE_URL" uv run python -m unittest discover -v
```

Only set the test variable when DATABASE_URL points to the dedicated test database. The integration tests use savepoints and roll back fixtures. Without the matching variable only the contract test runs. For deployment, review and back up the database before upgrading. Downgrades discard new tables and columns. Added PostgreSQL enum labels remain on downgrade to avoid rewriting existing values.

| Revision | Change |
| --- | --- |
| d134ea0ab40b | Adds session versions, password flags, patient codes and contact fields. Creates the two missing tables expected by the current text guideline retriever. |
| fc2a6fdb1c22 | Adds screening provenance, verification links, collection metadata, checklists and registration keys. |
| ffbf1c20fe82 | Adds result and report state, attachments, treatments, prescriptions, sessions, visits, threads, complaint provenance and inbox events. |
| ae84e120a813 | Adds optional facility methods, versions and expiry for batches, and orders existing screenings per patient. |
| b51071ce20fd | Adds the clinical review queue, durable graph checkpoints, page references and optional pgvector embeddings. |
| c21db4f09e37 | Adds chat state and agent_messages. Imports exchanges retained in real complaint checkpoints. |
| e752baf1d903 | Persists the patient stage for manual Programer confirmation. |
| a70b816fb032 | Records the reporting role on complaints and medication confirmations. Separates patient and companion chats. |

The current importer and retriever use the same versioned document schema. Check for separately provisioned tables named `guideline_documents` or `guideline_chunks` before upgrading. An existing incompatible table requires reconciliation first. The independent vector ingestion script targets a different schema and was not migrated or run. The new tables start empty.

## Client changes and decisions

- Use the HttpOnly `access_token` cookie. Configure `CORS_ORIGINS` as a comma-separated allowlist. Secure cookies default on. Authentication and issuance throttles are per process. Shared throttling needs deployment support. Password changes invalidate all sessions and require login again. A temporary login can access profile, change password and log out. A dedicated web password-change screen was outside this API revision.
- After patient login, check `GET /auth/me`. Complete any required password change first. When `user.is_companion` is null, send `POST /auth/confirm-user` with `{"is_companion": true}` for a companion or `{"is_companion": false}` for the patient. Store the replacement cookie. The original expiry and patient role remain unchanged. The selection lasts until logout or expiry and cannot be changed in place. This is self-reported attribution, separate from independently assigned caregiver accounts. Earlier complaints and medication confirmations retain unknown attribution.
- Programers manage only patient and lab accounts at their own facility. This overrides the proposed admin-only account policy. Patient creation through /users requires a matching unlinked patient. The existing database enum retains admin for compatibility, with no account management or dashboard privileges. Programers and doctors manage patient identity and appointments. Only doctors prescribe or change treatment. The Programer reviews submitted laboratory reports. Caregiver assignment assumes consent has been obtained separately. Linked access is checked on each request.
- Registration requires an `Idempotency-Key` and exactly one of `screening` and `screening_id`. New input from the registering lab is recorded as staff verified. A referenced screening must already be verified for that patient. Existing patients use only `patient_id`. The legacy categories adapter supports shared collection fields. Repeated keys return 409. Each specimen keeps its own collection time in Asia/Jakarta. Legacy screenings have unknown provenance until verified.
- Scan performs lookup only. Receipt requires a local collection or a dispatched batch. Testing consumes one daily quota slot at start in Asia/Jakarta, with the existing default of 30. Plans and batches do not reserve a second slot. Batch expiry is the earliest storage deadline. The examining cluster remains the lab authorization boundary. Facility methods are nullable until configured. No transport capacity or separate origin-to-destination delegation model exists. The existing storage durations and new workflow assumptions require local SOP review. QR and display codes currently share the existing non-identifying category label.
- The microscopy mapping uses BTA. Technical failures use the existing invalid result plus a technical outcome. A retry must reference the prior failed attempt. A valid recorded attempt completes the specimen without changing clinical diagnosis. One report per specimen remains. Report drafts use deterministic method and result text with a source snapshot. Human edits are separate. Corrections supply a complete nested result and version and invalidate any draft for revision. Submit and review require expected versions. Approval retains the stored `final` status. Final amendments are not implemented. PDFs are privately stored in PostgreSQL with a 10 MiB limit and parser validation. No malware scanner is integrated.
- Treatment initiation records a clinician-supplied decision reference. Populate the medication catalog with approved entries before prescribing. Times are distinct daily local times, with up to 12 per day and a maximum 730-day start-to-end interval for bounded generation. Each generated schedule ID represents one occurrence. Older recurring schedules still use schedule ID plus date. Changes preserve historical occurrences and retire future rows. Prescription changes require a full revised regimen. No automated dosing, interaction rules or confirmation correction workflow was introduced.
- Complaint intake now queues a [clinical support review](CLINICAL_AGENT_IMPLEMENTATION.md) while delivering immediate safety guidance and staff inbox events. The optional staff detail field `agent_review` supplies the identifiers for `POST /agent/resume`. Only an authorized human can approve a follow-up notification. Programer can approve booking or rescheduling from the existing complaint card. Appointment approval requires the proposed session ID in the additive `expected_session_id` field of `ResumeRequest`. Automatic clinical triage remains blocked. Manual intake accepts an idempotency key and real chat requires one. Simulations never queue clinical actions.
- Notifications cover complaint intake, approved follow-up, visit booking, rescheduling and final report publication. External delivery, comprehensive event fanout, a uniform page envelope and a request-ID error envelope remain outstanding. Existing arrays and FastAPI validation responses are retained with sensitive inputs removed. Role dashboards use receipts for lab activity because scan is read-only.

## Checks performed

All 12 API tests passed against isolated PostgreSQL. Upgrade, downgrade and re-upgrade of the new revisions and Alembic metadata comparison passed. Separate two-connection tests for a single remaining clinic slot and a single remaining testing slot each admitted one request and rejected the other with 409. No production database or external model was used.

The web check passed and all 12 Vitest tests passed. The server tests cover concurrent session isolation, excluding old tokens on login and rejecting invalid patient paths. QR parsing accepts both printed codes and legacy prefixed labels.

## Web integration

Run `bun run api:generate` in `apps/web` after exporting the FastAPI schema. The generated declarations in `src/lib/api.generated.d.ts` provide compile-time types. They do not validate HTTP responses at runtime.

The browser uses TanStack Svelte Query and Axios with `withCredentials` on the same origin. Query keys include the current account ID and any record identifiers. The programer dashboard preloads its query on client navigation. The pages subscribe to query results and show a loading state during the initial browser fetch. Successful mutations invalidate related queries. Login, logout and password changes clear cached data and notify other tabs to reload.

SvelteKit keeps the session guard and a limited set of API proxy routes on the server. Login relays the API's HttpOnly cookie. The guard and proxy forward only the current request's `access_token` to the private `API_URL`, which is `http://api:8000` in Compose. The server accepts an optional trailing `/api/v1` in this setting. Use HTTPS in deployment. For local HTTP testing only, set `COOKIE_SECURE=false` on the API. Configure the adapter's public origin correctly behind a reverse proxy so the login origin check succeeds. The API's IP throttle sees the web server address for proxied logins.

The web app supports programer, pasien and laboran. Other roles have no web dashboard. The API adds nullable `facility_name` to the session response and facility-scoped `today_appointments` to staff dashboards, using Jakarta time. Profile, password change, notifications and dashboards use live data. Patient lists keep NIK out of the response and use UUIDs for detail links. Programer can register patients, view final reports and validate complaints. New patients start in Terduga. Only a Programer in the same facility can move a patient to Terindikasi with `POST /patients/{patient_id}/indicate`. This action is idempotent and audited. Migration `e752baf1d903` preserves existing list assignments. Subsequent lab results and report approvals do not change the stage. Patient schedules, reminders, confirmations and screening submissions use the API. The existing screening form accepts one symptom and records unasked risk questions as unknown. The API supports richer histories and multiple symptoms. List screens currently fetch pages for local filtering, which can be costly for large facilities.

Lab scans are read-only until explicit receipt. Staff can list and create clinic sessions using Jakarta time. The web app checks overlaps before submitting. Concurrent writes may still overlap because FastAPI does not enforce this constraint. The schedule change inbox is deferred to P1. The existing review endpoint concerns medication schedules. The UI redirects old visit request links to the calendar. Prescribing still requires a doctor. The Programer approves or returns submitted reports from patient details. Programers use Profil → Kelola Akses to list accounts, create them and reset passwords. The web form takes the facility from the session and loads available patients with GET /patients?unlinked=true.

Asisten Keluhan loads the latest 40 exchanges from the active chat via `GET /agent/complaint-history?active_only=true&patient_id=UUID`. Keluhan baru closes the active thread via `POST /agent/threads/{thread_id}/close` with `expected_version`. The next message starts a fresh chat. Scroll up for older pages using the returned `before` cursor. A related update can amend an unreviewed complaint. The client uses the returned `thread_id` on subsequent messages. The web client opts into multi-turn chat with `conversational: true`. The default retains single-message reporting for older clients. A completed conversation sends one report to Programer → Keluhan. Programer reviews the summary, original messages and any verified guideline quotes, then selects Perlu periksa or Gawat darurat via `POST /complaints/{complaint_id}/decision`. Perlu periksa checks local availability immediately. Booking needs separate approval of the displayed time. Older queued Perlu periksa decisions can be recovered from Muat ulang on the review card. Only Programer can register patients. Laboran must select an existing patient from their facility and a receiving facility that supports the examination method. The current form stores the additional month in notes. Lab lists distinguish completed tests from published reports. The server proxies QR images and PDF attachments up to 10 MiB. Existing database seed records remain visible through normal API queries.

HTTP checks against the Bun production build and FastAPI used synthetic users and isolated PostgreSQL. Each supported role received an HttpOnly cookie, loaded its dashboard, profile and inbox, and cleared the cookie on logout. A patient requesting the programer dashboard was redirected to the patient dashboard. Patient registration and screening submission each returned 201 from FastAPI. The test used local HTTP with secure cookies disabled for that API process only.

Headless Chromium checks against FastAPI covered login, dashboards, inbox and logout for the three original web roles, patient registration, screening submission and refresh, and the error for an unknown specimen code.

A separate Chromium run against a local API fixture verified clinic session creation, Jakarta time conversion, calendar refresh, overlap rejection and sign-out across two tabs. Docker was unavailable for that run.

A subsequent production Chromium run with isolated FastAPI and PostgreSQL verified role redirects, patient complaint submission and staff visibility, specimen registration, QR rendering, receipt, eligibility, testing, result entry, PDF upload and byte-identical download, draft creation and submission for doctor review. Camera hardware and doctor approval were outside this run.

Chromium verified the programer flow through Profil → Kelola Akses on a production build with an isolated database. The programer created a lab account, reset its password and linked a new account to an existing patient. API tests cover denied roles and cross-facility access.


## Specimen workflow and Figma alignment

- Registration uses the signed-in lab as origin. The receiving lab can examine the sample. For referrals, staff must still approve and dispatch the existing batch before receipt. Batch management remains API-only. Origin staff can track a referral by its QR code.
- A QR scan opens the record. Receipt, eligibility, recollection and testing are separate writes. The timeline uses recorded events and leaves future milestones undated. The final milestone requires report approval.
- The lab chooses an active Programer from the originating facility. An empty reviewer sends the report to that facility's Programer queue. Reports assigned to a legacy doctor also enter the originating Programer queue.
- The local LangGraph draft uses recorded facts and the newest attached TCM PDF. A deterministic pypdf tool copies recognized result lines from a single text page. Other formats require manual review. The result selector stays visible with an attachment because the lab must confirm the structured result. No external model, inferred diagnosis or automatic approval is involved.
- The web client saves the result, uploads the optional PDF, then requests the draft. A failed upload or draft request can be retried from the committed result. The lab can edit the draft and submit it. Programer review requires the current version and a reason for a return.
- Existing patient and specimen identifiers remain unchanged. The web app displays full identifiers even when they are longer than the Figma examples. No new database migration is required for this revision.
