# Graph Report - sigap-tb  (2026-12-30)

## Corpus Check
- 266 files · ~56,310 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 16 file(s) not represented in the graph (top: (none) 11, .lock 2, .example 1)

## Summary
- 1594 nodes · 4007 edges · 122 communities (89 shown, 33 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 113 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Authentication and Profiles
- Core AI Audit Models
- Laboran Batch Workflow
- Authentication Services
- AI Agent Graph
- Shared UI Components
- Staff Account Management
- API Request Schemas
- Reusable Form Components
- Patient Specimen Views
- Specimen Registration Services
- Patient Medication Records
- Frontend API Access
- Clinic Scheduling
- Complaint Appointment Queue
- New Specimen Draft
- Docker Compose Stack
- Patient Health Forms
- Patient Medication Home
- Laboratory Result Entry
- Frontend Package Dependencies
- Medication Scheduling Form
- Specimen Result Options
- Specimen Facility Data
- Web Package Tooling
- Complaint Detail Workflow
- Schedule Page Headers
- TB Screening Schema
- Web Lint Configuration
- Patient Home Dashboard
- Specimen Barcode Scanning
- Laboratory Specimen History
- Frontend Runtime Dependencies
- Staff Program Dashboard
- Patient Assistant Chat
- Autocomplete Component
- Specimen Countdown Summary
- Complaint API Routes
- Form Draft Restoration
- Laboran Result Draft
- Database Migration Configuration
- QR Scanner Workflow
- Patient Schedule Draft
- Specimen Eligibility Draft
- Deployment Architecture Docs
- Frontend Script Commands
- Programmer Schedule Draft
- Manual Specimen Entry
- Patient Registration Header
- Laboratory Notifications
- Eligibility Review Form
- Schedule API Routes
- File Picker Component
- Application Navigation
- Patient Registration Schema
- Dummy Patient Screening
- Caregiver API Routes
- Patient Medication Card
- Field Select Component
- Patient Profile Pages
- Basic UI Components
- Experience Questionnaire
- Staff Notifications
- Laboran Migration Merge
- Caregiver Role Migrations
- Medication Adherence API
- Svelte Build Configuration
- Cross Page Draft Clearing
- Patient Result Details
- Project Overview
- Screening API Routes
- Laboratory Specimen Listing
- Laboran Notifications
- Specimen Status Tracking
- Patient Notifications
- Staff Notice Page
- TypeScript Configuration
- Guideline Vector Migration
- Collection Fields Migration
- Report Test Fields Migration
- Health Banner Illustration
- Specimen QR Metadata
- Screening Answer Form
- Laboran Profile Page
- Patient Profile Page
- Staff Profile Page
- API Application Architecture
- Case Summary API
- API Screening Documentation
- Specimen SOP Documentation
- Frontend Architecture Docs
- Environment Variable Validation
- Leave Confirmation Guard
- Leave Guard Events
- Guideline Chunk Migration
- Report Source Migration
- Report Copy Migration
- Treatment Screening Migration
- Initial Database Migration
- Screening Category Migration
- AI Report Approval
- Database Migration Documentation
- Terminal Agent Safeguards
- Prettier Formatting Config
- Web Library Documentation
- Svelte Document Shell
- Dummy Data Conventions
- Patient Lookup Controls
- Docker Database Lifecycle
- Web Validation Commands
- API Testing Status
- Application Favicon
- PDF Icon Asset
- Specimen Icon Asset
- Patient Avatar Asset
- Medication Pill Asset
- Search Engine Rules
- API Package Identity
- QR Code Asset

## God Nodes (most connected - your core abstractions)
1. `User` - 86 edges
2. `@lucide/svelte` - 57 edges
3. `@sveltejs/kit` - 51 edges
4. `Base` - 40 edges
5. `svelte` - 36 edges
6. `getSessionUser()` - 35 edges
7. `requireStaff()` - 29 edges
8. `sveltekit-superforms` - 27 edges
9. `UserRole` - 26 edges
10. `require_facility()` - 24 edges

## Surprising Connections (you probably didn't know these)
- `Compose API_URL` --semantically_similar_to--> `Internal API Service URL`  [INFERRED] [semantically similar]
  apps/web/AGENTS.md → AGENTS.md
- `search_guidelines()` --uses--> `GuidelineChunk`  [INFERRED]
  apps/api/app/core/agent/retriever.py → apps/api/app/core/databases/models/labor.py
- `get_payload()` --uses--> `RevokedToken`  [INFERRED]
  apps/api/app/core/services/auth.py → apps/api/app/core/databases/models/audit.py
- `User` --uses--> `UserRole`  [INFERRED]
  apps/api/app/core/databases/models/identity.py → apps/api/app/core/databases/models/enums.py
- `UserResponse` --uses--> `UserRole`  [INFERRED]
  apps/api/app/core/databases/schemas.py → apps/api/app/core/databases/models/enums.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Services Orchestrated by Docker Compose** — agents_web_frontend, agents_api_backend, agents_postgresql_database [EXTRACTED 1.00]
- **Laboratory Registration Data Bundle** — apps_api_readme_patient_record, apps_api_readme_initial_screening, apps_api_readme_specimen_registration [EXTRACTED 1.00]
- **Respiratory Healthcare Illustration** — apps_web_src_lib_assets_patient_health_banner_lungs, apps_web_src_lib_assets_patient_health_banner_lung_radiograph, apps_web_src_lib_assets_patient_health_banner_virus_particles, apps_web_src_lib_assets_patient_health_banner_medical_record, apps_web_src_lib_assets_patient_health_banner_medicine_container [EXTRACTED 1.00]

## Communities (122 total, 33 thin omitted)

### Community 0 - "Authentication and Profiles"
Cohesion: 0.06
Nodes (40): App, Locals, MeResponse, Role, ROLE_LABELS, SessionUser, DEMO_ACCOUNTS, DemoAccount (+32 more)

### Community 1 - "Core AI Audit Models"
Cohesion: 0.13
Nodes (48): AiLog, AISuggestion, AuditLog, RevokedToken, Base, Complaint, Referral, AdherenceMonitoringStatus (+40 more)

### Community 2 - "Laboran Batch Workflow"
Cohesion: 0.09
Nodes (34): User, SampleBatch, SampleBatchItem, approve_batch(), approve_report(), create_report_draft(), dispatch_batch(), enter_test_result() (+26 more)

### Community 3 - "Authentication Services"
Cohesion: 0.13
Nodes (20): get_db(), UserRole, MedicationSchedule, Patient, authenticate_user(), create_access_token(), current_lab_technician(), current_user() (+12 more)

### Community 4 - "AI Agent Graph"
Cohesion: 0.06
Nodes (16): AgentState, approval(), call_llm(), retrieve(), route_llm(), should_continue(), search_guidelines(), command_line_tool() (+8 more)

### Community 5 - "Shared UI Components"
Cohesion: 0.05
Nodes (28): Props, { variant = 'primary', class: className, children, ...rest }, variants, motion, { open, label, onclose, children }, Props, copied, { password, name, ondone } (+20 more)

### Community 6 - "Staff Account Management"
Cohesion: 0.09
Nodes (31): LaboranForm, laboranSchema, ForgotMessage, forgotSchema, loginSchema, resetSchema, addLaboran(), accountForToken() (+23 more)

### Community 7 - "API Request Schemas"
Cohesion: 0.09
Nodes (32): AdherenceMonitoringCreate, ComplaintCreate, ComplaintEscalationCreate, ComplaintFollowUpCreate, ComplaintTriageCreate, DailySamplePlanRead, GuidelineQuery, LabQuotaCreate (+24 more)

### Community 8 - "Reusable Form Components"
Cohesion: 0.05
Nodes (30): { name, legend, options, value = $bindable() }, Props, clear(), motion, { open = $bindable(), label, children }, Props, index, { label, tabs, value = $bindable(), onchange } (+22 more)

### Community 9 - "Patient Specimen Views"
Cohesion: 0.06
Nodes (26): duration, open, Patient, { patient }, unfinished(), category, href, Props (+18 more)

### Community 10 - "Specimen Registration Services"
Cohesion: 0.15
Nodes (20): SpecimenStorageMethod, Specimen, SpecimenEligibilityCheck, SpecimenCreate, SpecimenEligibilityCreate, SpecimenRegistrationCreate, calculate_storage_deadline(), create_specimen() (+12 more)

### Community 11 - "Patient Medication Records"
Cohesion: 0.11
Nodes (31): MedicationForm, addMedication(), examinationsOf(), Insight, insightOf(), INSIGHTS, markIndicated(), MEDICATIONS (+23 more)

### Community 12 - "Frontend API Access"
Cohesion: 0.07
Nodes (19): api, elapsed, { expand }, open, isPassword, {
		label,
		name,
		value = $bindable(''),
		error,
		icon: Icon,
		type = 'text',
		...rest
	}, Props, revealed (+11 more)

### Community 13 - "Clinic Scheduling"
Cohesion: 0.13
Nodes (22): jakarta(), nowJakarta(), ScheduleForm, scheduleSchema, todayJakarta(), addDays(), addSession(), Session (+14 more)

### Community 14 - "Complaint Appointment Queue"
Cohesion: 0.14
Nodes (23): todayAppointments(), Complaint, COMPLAINTS, decideComplaint(), Decision, findComplaint(), listComplaints(), newComplaintCount() (+15 more)

### Community 15 - "New Specimen Draft"
Cohesion: 0.07
Nodes (25): birthDate, choice, clear(), { data }, Draft, draftKey, facilityError, facilityItems (+17 more)

### Community 16 - "Docker Compose Stack"
Cohesion: 0.07
Nodes (26): build, depends_on, env_file, environment, condition, env_file, healthcheck, image (+18 more)

### Community 17 - "Patient Health Forms"
Cohesion: 0.12
Nodes (18): changed, complete, { data, saved, byCompanion }, { form, errors, submitting, enhance }, motion, Props, cleanHealthData(), COMPLAINTS (+10 more)

### Community 18 - "Patient Medication Home"
Cohesion: 0.14
Nodes (18): clock(), Intake, intakes, markTaken(), medication(), patientHome(), today(), hasUnread() (+10 more)

### Community 19 - "Laboratory Result Entry"
Cohesion: 0.09
Nodes (16): confirmReset, { data, patientId, supervisors, today, savedFile, username }, draftKey, FIELDS, { form, errors, message, submitting, enhance, reset }, initial, longDate, Props (+8 more)

### Community 20 - "Frontend Package Dependencies"
Cohesion: 0.10
Nodes (20): devDependencies, @fontsource-variable/plus-jakarta-sans@5.3.1, @lucide/svelte@1.96.0, prettier-plugin-svelte@^4.1.1, svelte@^5.57.3, svelte-check@^4.7.8, @sveltejs/kit@^3.2.0, @sveltejs/vite-plugin-svelte@^7.3.1 (+12 more)

### Community 21 - "Medication Scheduling Form"
Cohesion: 0.12
Nodes (13): { label, name, type, value = $bindable(''), max, placeholder, error }, Props, text, medicationSchema, MEDICINES, TABLETS, { data }, draftKey (+5 more)

### Community 22 - "Specimen Result Options"
Cohesion: 0.14
Nodes (14): resultSchema, LAB_SUPERVISORS, LabResult, QUANTITY_OPTIONS, RESULT_FILE, RIFAMPICIN_OPTIONS, SpecimenPeriod, STATUS (+6 more)

### Community 23 - "Specimen Facility Data"
Cohesion: 0.16
Nodes (12): DESTINATION_FACILITIES, EXAMINING_FACILITY, ORIGIN_FACILITY, findPatient(), addSpecimen(), DUMMY_SPECIMENS, facilities, createSpecimenCode() (+4 more)

### Community 24 - "Web Package Tooling"
Cohesion: 0.11
Nodes (18): playwright@^1.65.1, prettier@^3.10.1, prettier-plugin-tailwindcss@^0.8.1, @types/node@^26, typescript@^6.0.3, @vitest/browser-playwright@^5.1.0, imports, #lib (+10 more)

### Community 25 - "Complaint Detail Workflow"
Cohesion: 0.13
Nodes (14): complaintStatus(), isUrgent(), State, CHOICES, chosen, complaint, { data }, sending (+6 more)

### Community 26 - "Schedule Page Headers"
Cohesion: 0.15
Nodes (9): { title }, add, { data }, format(), long(), Props, short(), { data } (+1 more)

### Community 27 - "TB Screening Schema"
Cohesion: 0.12
Nodes (9): lab, lastDose, month, otherComplaint, patient, sampleSchema, screening, Screening (+1 more)

### Community 28 - "Web Lint Configuration"
Cohesion: 0.13
Nodes (13): gitignorePath, eslint@^10.15.0, eslint-config-prettier@^10.1.8, @eslint/js@^10.0.1, eslint-plugin-svelte@^3.24.1, globals@^17.14.0, typescript-eslint@^8.72.2, eslint (+5 more)

### Community 29 - "Patient Home Dashboard"
Cohesion: 0.18
Nodes (8): { title, children }, companion, { data }, Props, Props, { title, date, done }, companion, { data }

### Community 30 - "Specimen Barcode Scanning"
Cohesion: 0.24
Nodes (10): recordScan(), scanned, scannedToday(), findByCode(), openSpecimen(), needsCheck(), actions, load() (+2 more)

### Community 31 - "Laboratory Specimen History"
Cohesion: 0.15
Nodes (12): statusOf(), active, category, { data }, date, duration, items, report (+4 more)

### Community 32 - "Frontend Runtime Dependencies"
Cohesion: 0.14
Nodes (9): dependencies, axios@^1.23.0, qrcode@1.5.4, @tanstack/svelte-query@^6.4.14, { children }, queryClient, axios, qrcode (+1 more)

### Community 33 - "Staff Program Dashboard"
Cohesion: 0.15
Nodes (9): { name, facility, hasUnread = false }, Props, all, { data }, duration, Props, summaries, visible (+1 more)

### Community 34 - "Patient Assistant Chat"
Cohesion: 0.19
Nodes (11): Reply, replyTo(), RULES, { data }, draft, Message, messages, motion (+3 more)

### Community 35 - "Autocomplete Component"
Cohesion: 0.15
Nodes (10): active, choose(), duration, {
		id,
		label,
		name,
		value = $bindable(),
		items,
		placeholder,
		inputmode = 'text',
		maxlength,
		error,
		oninput,
		onselect
	}, Item, keydown(), open, Props (+2 more)

### Community 36 - "Specimen Countdown Summary"
Cohesion: 0.14
Nodes (12): clock, { deadline, class: className }, now, Props, date, fields, Props, { specimen } (+4 more)

### Community 37 - "Complaint API Routes"
Cohesion: 0.36
Nodes (7): escalate_complaint(), follow_up_complaint(), get_complaint_for_user(), list_complaints(), serialize_complaint(), submit_complaint(), triage_complaint()

### Community 38 - "Form Draft Restoration"
Cohesion: 0.18
Nodes (9): drafts, readDraft(), saveDraft(), keep(), { data }, draftKey, { form, errors, message, submitting, enhance }, initial (+1 more)

### Community 39 - "Laboran Result Draft"
Cohesion: 0.15
Nodes (8): confirming, { data, form }, date, fields, pending, sent, success, time

### Community 40 - "Database Migration Configuration"
Cohesion: 0.20
Nodes (3): run_migrations_offline(), run_migrations_online(), get_database_url()

### Community 41 - "QR Scanner Workflow"
Cohesion: 0.21
Nodes (9): qr-scanner@1.4.2, parseSpecimenQr(), code, duration, handle(), live, message, readPhoto() (+1 more)

### Community 42 - "Patient Schedule Draft"
Cohesion: 0.17
Nodes (8): { onremove }, QUOTAS, { data }, draftKey, { form, errors, submitting, enhance }, initial, quotas, restored

### Community 43 - "Specimen Eligibility Draft"
Cohesion: 0.21
Nodes (9): ageOf(), requireSpecimen(), deadlineOf(), ELIGIBILITY_CHECKS, actions, load(), actions, load() (+1 more)

### Community 44 - "Deployment Architecture Docs"
Cohesion: 0.20
Nodes (10): API Backend, Internal API Service URL, Compose PostgreSQL Environment Variables, docker compose up --build, Docker Compose Monolith Architecture, PostgreSQL Database, Web Frontend, Web Host Port 3000 (+2 more)

### Community 45 - "Frontend Script Commands"
Cohesion: 0.18
Nodes (11): scripts, build, check, check:watch, dev, format, lint, prepare (+3 more)

### Community 46 - "Programmer Schedule Draft"
Cohesion: 0.18
Nodes (7): { children }, { data }, draftKey, { form, errors, submitting, enhance }, initial, quotas, restored

### Community 47 - "Manual Specimen Entry"
Cohesion: 0.24
Nodes (7): { data }, { form, errors, submitting, enhance }, Props, specimenCodeSchema, PREFIX, SPECIMEN_CODE, SpecimenCategory

### Community 48 - "Patient Registration Header"
Cohesion: 0.18
Nodes (7): { title, back }, clear(), { data }, draftKey, { form, errors, submitting, enhance }, initial, restored

### Community 49 - "Laboratory Notifications"
Cohesion: 0.22
Nodes (8): hasUnread(), isUnread(), items, longDate, notificationGroups(), read, sent, waiting

### Community 50 - "Eligibility Review Form"
Cohesion: 0.18
Nodes (9): checked, { data, form }, Draft, draftKey, duration, pending, reason, restored (+1 more)

### Community 51 - "Schedule API Routes"
Cohesion: 0.33
Nodes (5): get_my_schedule(), get_patient_schedule(), request_schedule_change(), review_schedule_change(), serialize_patient_schedule()

### Community 52 - "File Picker Component"
Cohesion: 0.22
Nodes (8): dragging, drop(), duration, message, { name, file = $bindable(), error }, pick(), Props, size

### Community 53 - "Application Navigation"
Cohesion: 0.27
Nodes (5): { items }, NAVIGATION, NavItem, { data, children }, focused

### Community 54 - "Patient Registration Schema"
Cohesion: 0.24
Nodes (6): PatientForm, patientSchema, SEXES, actions, load(), today()

### Community 55 - "Dummy Patient Screening"
Cohesion: 0.29
Nodes (6): APPOINTMENTS, Patient, PATIENTS, searchPatients(), PATIENT_SCREENING, POST()

### Community 56 - "Caregiver API Routes"
Cohesion: 0.28
Nodes (3): assign_patient_caregiver(), list_patient_caregivers(), remove_patient_caregiver()

### Community 57 - "Patient Medication Card"
Cohesion: 0.22
Nodes (5): duration, { name, time, taken, companionTime }, pending, Props, { data }

### Community 58 - "Field Select Component"
Cohesion: 0.22
Nodes (5): duration, {
		name,
		label,
		value = $bindable(),
		options,
		placeholder = 'Pilih',
		hint,
		disabled = false,
		error
	}, open, Props, selected

### Community 59 - "Patient Profile Pages"
Cohesion: 0.25
Nodes (4): back, { data }, choice, options

### Community 60 - "Basic UI Components"
Cohesion: 0.32
Nodes (4): { class: className = '', children }, { errors }, { children }, svelte

### Community 61 - "Experience Questionnaire"
Cohesion: 0.25
Nodes (7): { answers = $bindable(), errors, filledByPatient }, COMPLAINTS, duration, HISTORY, LAST, Name, Props

### Community 62 - "Staff Notifications"
Cohesion: 0.32
Nodes (6): hasUnread(), isUnread(), items, longDate, notificationGroups(), read

### Community 65 - "Medication Adherence API"
Cohesion: 0.38
Nodes (3): confirm_medication_intake(), get_patient_adherence(), record_adherence_monitoring()

### Community 66 - "Svelte Build Configuration"
Cohesion: 0.29
Nodes (6): @sveltejs/adapter-bun@^1.0.1, @tailwindcss/vite@^4.3.5, vite@^8.3.8, @sveltejs/adapter-bun, @tailwindcss/vite, vite

### Community 67 - "Cross Page Draft Clearing"
Cohesion: 0.29
Nodes (7): dropDraft(), clear(), submit(), clear(), clear(), clear(), clear()

### Community 68 - "Patient Result Details"
Cohesion: 0.29
Nodes (5): { data }, examined, last, LEVELS, line

### Community 69 - "Project Overview"
Cohesion: 0.33
Nodes (3): Agentic AI System, SIGAP-TB, SIGAP-TB

### Community 71 - "Laboratory Specimen Listing"
Cohesion: 0.40
Nodes (3): { title, hasUnread = false }, { data }, @lucide/svelte

### Community 72 - "Laboran Notifications"
Cohesion: 0.33
Nodes (4): back, { data }, duration, origins

### Community 73 - "Specimen Status Tracking"
Cohesion: 0.33
Nodes (4): { data }, REACHED, stamp, steps

### Community 74 - "Patient Notifications"
Cohesion: 0.33
Nodes (4): back, { data }, duration, origins

### Community 75 - "Staff Notice Page"
Cohesion: 0.33
Nodes (4): back, { data }, duration, origins

### Community 76 - "TypeScript Configuration"
Cohesion: 0.33
Nodes (5): compilerOptions, strict, types, extends, $app/tsconfig

### Community 80 - "Health Banner Illustration"
Cohesion: 0.40
Nodes (5): Lung Radiograph Illustration, Lungs, Medical Record Form, Medicine Container, Virus Particles

### Community 81 - "Specimen QR Metadata"
Cohesion: 0.70
Nodes (4): specimenQrText(), specimenTiming(), periodLabel(), load()

### Community 82 - "Screening Answer Form"
Cohesion: 0.40
Nodes (4): ANSWERS, methodOf(), PERIODS, SCREENING_QUESTIONS

### Community 83 - "Laboran Profile Page"
Cohesion: 0.40
Nodes (3): { data }, menu, profile

### Community 84 - "Patient Profile Page"
Cohesion: 0.40
Nodes (3): { data }, menu, profile

### Community 85 - "Staff Profile Page"
Cohesion: 0.40
Nodes (3): { data }, menu, profile

### Community 86 - "API Application Architecture"
Cohesion: 0.50
Nodes (4): API Application Layout, FastAPI Backend, Python 3.14 Runtime, uv Dependency Manager

### Community 88 - "API Screening Documentation"
Cohesion: 0.50
Nodes (4): Authenticated Specimen QR Endpoint, Initial Patient Screening, Patient Record, Specimen Registration

### Community 89 - "Specimen SOP Documentation"
Cohesion: 0.50
Nodes (3): Specimen Eligibility Decision, Facility Specimen Queue, Initial Specimen Storage Limits

### Community 90 - "Frontend Architecture Docs"
Cohesion: 0.50
Nodes (4): Bun Tooling and Lockfile, Svelte 5, SvelteKit Frontend, Web Routes and Shared Library Layout

### Community 91 - "Environment Variable Validation"
Cohesion: 0.50
Nodes (3): zod@4.6.7, variables, zod

### Community 101 - "AI Report Approval"
Cohesion: 0.67
Nodes (3): AI Draft Editing, Final Report Approval, Test Report Draft

### Community 105 - "Web Library Documentation"
Cohesion: 0.67
Nodes (3): Svelte sv CLI, Tailwind Feature Addition, Third-Party Web Libraries

### Community 106 - "Svelte Document Shell"
Cohesion: 0.67
Nodes (3): SvelteKit HTML Document Shell, Indonesian Document Language, SvelteKit Head and Body Placeholders

### Community 108 - "Patient Lookup Controls"
Cohesion: 0.67
Nodes (3): lookup(), select(), use()

## Knowledge Gaps
- **41 isolated node(s):** `sigap-tb-api`, `$app/tsconfig`, `PostgreSQL Database`, `docker compose down`, `pgdata Named Volume` (+36 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 713 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **33 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `@lucide/svelte` connect `Laboratory Specimen Listing` to `Shared UI Components`, `Reusable Form Components`, `Patient Specimen Views`, `Frontend API Access`, `New Specimen Draft`, `Patient Health Forms`, `Laboratory Result Entry`, `Frontend Package Dependencies`, `Medication Scheduling Form`, `Web Package Tooling`, `Complaint Detail Workflow`, `Schedule Page Headers`, `Patient Home Dashboard`, `Laboratory Specimen History`, `Staff Program Dashboard`, `Patient Assistant Chat`, `Laboran Result Draft`, `QR Scanner Workflow`, `Patient Schedule Draft`, `Patient Registration Header`, `Eligibility Review Form`, `File Picker Component`, `Application Navigation`, `Patient Medication Card`, `Field Select Component`, `Patient Profile Pages`, `Basic UI Components`, `Experience Questionnaire`, `Patient Result Details`, `Laboran Notifications`, `Specimen Status Tracking`, `Patient Notifications`, `Staff Notice Page`, `Laboran Profile Page`, `Patient Profile Page`, `Staff Profile Page`, `Leave Confirmation Guard`?**
  _High betweenness centrality (0.043) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `User` (e.g. with `UserRole` and `get_current_user()`) actually correct?**
  _`User` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `sigap-tb-api`, `$app/tsconfig`, `PostgreSQL Database` to the rest of the system?**
  _41 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Authentication and Profiles` be split into smaller, more focused modules?**
  _Cohesion score 0.060641627543035995 - nodes in this community are weakly interconnected._
- **Why does `@sveltejs/kit` connect `Authentication and Profiles` to `Staff Account Management`, `Patient Medication Records`, `Clinic Scheduling`, `Complaint Appointment Queue`, `Patient Health Forms`, `Patient Medication Home`, `Frontend Package Dependencies`, `Specimen Result Options`, `Specimen Facility Data`, `Web Package Tooling`, `Specimen Barcode Scanning`, `Specimen Eligibility Draft`, `Patient Registration Schema`, `Dummy Patient Screening`, `Svelte Build Configuration`, `Specimen QR Metadata`, `Environment Variable Validation`?**
  _High betweenness centrality (0.026) - this node is a cross-community bridge._
- **Should `Core AI Audit Models` be split into smaller, more focused modules?**
  _Cohesion score 0.12949956101843724 - nodes in this community are weakly interconnected._
- **Why does `svelte` connect `Basic UI Components` to `Shared UI Components`, `Reusable Form Components`, `Patient Specimen Views`, `Frontend API Access`, `New Specimen Draft`, `Patient Health Forms`, `Laboratory Result Entry`, `Frontend Package Dependencies`, `Medication Scheduling Form`, `Web Package Tooling`, `Patient Home Dashboard`, `Laboratory Specimen History`, `Staff Program Dashboard`, `Patient Assistant Chat`, `Autocomplete Component`, `Form Draft Restoration`, `QR Scanner Workflow`, `Patient Schedule Draft`, `Programmer Schedule Draft`, `Manual Specimen Entry`, `Patient Registration Header`, `Eligibility Review Form`, `File Picker Component`, `Application Navigation`, `Patient Medication Card`, `Field Select Component`, `Experience Questionnaire`, `Laboran Notifications`, `Patient Notifications`, `Staff Notice Page`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._