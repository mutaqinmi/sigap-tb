import json
from pathlib import Path
import os
import unittest
from datetime import UTC, datetime, timedelta
from io import BytesIO
from uuid import uuid4

from core.databases.engine import engine, get_db
from core.databases.models import Cluster, ClusterType, Patient, User, UserRole
from core.services.auth import create_access_token, hasher
from core.services.specimens import WIB
from fastapi.testclient import TestClient
from main import app
from pypdf import PdfWriter
from sqlalchemy.orm import Session


class Contract(unittest.TestCase):
    def test_contract(self):
        paths = app.openapi()["paths"]
        self.assertEqual(
            json.loads((Path(__file__).resolve().parents[1] / "openapi.json").read_text()),
            app.openapi(),
        )
        ids = []
        for path, methods in paths.items():
            self.assertTrue(path.startswith("/api/v1/"))
            for operation in methods.values():
                ids.append(operation["operationId"])
                if path not in ("/api/v1/", "/api/v1/auth/login"):
                    self.assertTrue(operation.get("security"), path)
        self.assertEqual(len(ids), 95)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(list(paths["/api/v1/auth/logout"]), ["post"])


@unittest.skipUnless(
    os.getenv("API_TEST_DATABASE_URL")
    and os.getenv("API_TEST_DATABASE_URL") == os.getenv("DATABASE_URL"),
    "Requires a dedicated migrated PostgreSQL database",
)
class Workflow(unittest.TestCase):
    def setUp(self):
        connection = engine.connect()
        self.addCleanup(connection.close)
        transaction = connection.begin()
        self.addCleanup(transaction.rollback)

        def sessions():
            with Session(
                connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
            ) as db:
                yield db

        app.dependency_overrides[get_db] = sessions
        self.addCleanup(app.dependency_overrides.clear)
        self.client = TestClient(app, base_url="https://testserver/api/v1/")
        self.addCleanup(self.client.close)
        self.roles = {}
        from core.databases.models.workflows import Medication

        with Session(
            connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
        ) as db:
            facility = Cluster(name="Fixture", type=ClusterType.hospital)
            db.add(facility)
            db.flush()
            self.facility = str(facility.id)
            other = Cluster(name="Other", type=ClusterType.hospital)
            db.add(other)
            db.flush()
            outsider = User(
                username=str(uuid4()),
                role=UserRole.doctor,
                full_name="Fixture",
                cluster_id=other.id,
                hashed_password="disabled",
            )
            db.add(outsider)
            self.roles["outsider"] = outsider
            for key, role in (("foreign_lab", UserRole.lab_technician), ("foreign_patient", UserRole.patient)):
                foreign = User(
                    username=str(uuid4()), role=role, full_name="Other",
                    cluster_id=other.id, hashed_password="disabled",
                )
                db.add(foreign)
                self.roles[key] = foreign
            db.flush()
            foreign_patient = Patient(
                name="Other", cluster_id=other.id, user_id=self.roles["foreign_patient"].id
            )
            db.add(foreign_patient)
            db.flush()
            self.foreign_patient = str(foreign_patient.id)
            drug = Medication(name=str(uuid4()))
            db.add(drug)
            db.flush()
            self.drug = str(drug.id)
            for role in UserRole:
                user = User(
                    username=str(uuid4()),
                    full_name="Fixture",
                    role=role,
                    cluster_id=facility.id,
                    is_caregiver=role == UserRole.caregiver,
                    hashed_password=hasher.hash("fixture-password")
                    if role == UserRole.patient
                    else "disabled",
                )
                self.roles[role.value] = user
                db.add(user)
            db.flush()
            patient = Patient(
                name="Fixture", cluster_id=facility.id, user_id=self.roles["pasien"].id
            )
            db.add(patient)
            db.commit()
            self.patient = str(patient.id)
        self.as_role("pasien")

    def as_role(self, role):
        self.client.cookies.clear()
        self.client.cookies.set("access_token", create_access_token(self.roles[role]))

    def call(self, path, data=None, code=200, method=None, **kw):
        response = self.client.request(
            method or ("GET" if data is None else "POST"), path, json=data, **kw
        )
        self.assertEqual(response.status_code, code, (path, response.content[:300]))
        if response.content and response.headers.get("content-type") == "application/json":
            return response.json()
        return response.content

    def test_auth(self):
        self.client.cookies.clear()
        self.call("auth/me", code=401)
        self.call(
            "auth/login", dict(username=self.roles["pasien"].username, password="fixture-password")
        )
        self.assertEqual(self.call("auth/me")["user"]["patient_ids"], [self.patient])
        self.call(
            "auth/password",
            dict(current_password="fixture-password", new_password="replacement-123"),
            204,
            "PATCH",
        )
        self.call("auth/me", code=401)
        self.call(
            "auth/login", dict(username=self.roles["pasien"].username, password="replacement-123")
        )
        self.call("auth/logout", {})
        self.call("auth/me", code=401)

    def test_lab(self):
        s = self.call("screenings?patient_id=" + self.patient, {"smoking": "tidak"}, 201)
        self.as_role("laboran")
        v = self.call(
            f"screenings/{s['id']}/verification",
            {"corrections": {"smoking": "ya"}, "correction_notes": "fixture"},
            201,
        )
        self.assertEqual(
            self.call("patients/" + self.patient + "/screenings")[1]["smoking"], "tidak"
        )
        now = datetime.now(WIB) - timedelta(minutes=5)
        item = dict(
            category="pagi",
            test_method="tcm",
            collected_date=str(now.date()),
            collected_time=str(now.time()),
            storage_method="refrigerator",
            origin_cluster_id=self.facility,
            examining_cluster_id=self.facility,
        )
        data = dict(patient=dict(patient_id=self.patient), screening_id=v["id"], specimens=[item])
        headers = {"Idempotency-Key": "fixture"}
        row = self.call("specimens/registration", data, 201, headers=headers)["specimens"][0]
        self.call("specimens/registration", data, 409, headers=headers)
        path = "specimens/" + row["id"]
        self.assertEqual(
            self.call("sample-intake/scan", {"qr_code": row["qr_code"]})["status"], "dikumpulkan"
        )
        self.assertTrue(self.call(path + "/qrcode").startswith(b"\x89PNG"))
        self.call(path + "/start-testing", {}, 409)
        self.call(path + "/receive", {})
        self.call(
            path + "/eligibility",
            dict(
                eligible=True,
                container_intact=True,
                label_match=True,
                sufficient_volume=True,
                storage_compliant=True,
            ),
        )
        self.call(path + "/start-testing", {})
        failed = dict(
            specimen_id=row["id"],
            exam_date=str(now.date()),
            exam_time=str(now.time()),
            method="tcm",
            result="invalid",
            technical_outcome="error",
        )
        self.call("test-results", dict(failed, result="negatif"), 422)
        attempt = self.call("test-results", failed, 201)
        self.call("test-results", failed, 409)
        self.call("reports/drafts", dict(test_result_id=attempt["id"]), 409)
        result = self.call(
            "test-results",
            dict(
                specimen_id=row["id"],
                previous_attempt_id=attempt["id"],
                exam_date=str(now.date()),
                exam_time=str(now.time()),
                method="tcm",
                result="negatif",
                mycobacterium_tuberculosis_indication="tidak terdeteksi",
            ),
            201,
        )
        self.assertEqual(len(self.call(path + "/timeline")), 6)
        attachments = "test-results/" + result["id"] + "/attachments"
        pdf = PdfWriter()
        pdf.add_blank_page(50, 50)
        stream = BytesIO()
        pdf.write(stream)
        self.call(
            attachments,
            method="POST",
            code=422,
            files={"file": ("x.pdf", b"fake", "application/pdf")},
        )
        self.call(
            attachments,
            method="POST",
            code=413,
            files={"file": ("large.pdf", b"x" * (10 * 1024 * 1024 + 1), "application/pdf")},
        )
        f = self.call(
            attachments,
            method="POST",
            code=201,
            files={"file": ("x.pdf", stream.getvalue(), "application/pdf")},
        )
        self.assertEqual(self.call(attachments + "/" + f["id"]), stream.getvalue())
        self.as_role("outsider")
        self.call(attachments + "/" + f["id"], code=404)
        self.as_role("laboran")
        report = self.call("reports/drafts", {"test_result_id": result["id"]}, 201)
        url = "reports/" + report["id"]
        correction = dict(
            expected_version=1,
            result=dict(
                specimen_id=row["id"],
                previous_attempt_id=attempt["id"],
                exam_date=str(now.date()),
                exam_time=str(now.time()),
                method="tcm",
                result="negatif",
                mycobacterium_tuberculosis_indication="tidak terdeteksi",
                notes="updated",
            ),
        )
        self.call("test-results/" + result["id"], correction, method="PATCH")
        self.call(url + "/submit", {"expected_version": 2}, 409)
        updated = self.call(url, dict(expected_version=2, ai_draft="reviewed"), method="PUT")
        self.assertEqual(updated["ai_draft"], report["ai_draft"])
        self.call(url + "/submit", {"expected_version": 3})
        self.call(
            "test-results/" + result["id"], dict(correction, expected_version=2), 409, "PATCH"
        )
        payload = dict(expected_version=4, decision="approve", final_content="fixture")
        self.call(url + "/approval", payload, 403)
        self.as_role("dokter")
        self.call(url + "/approval", dict(payload, expected_version=1), 409)
        self.call(url + "/approval", payload)
        self.call(url + "/approval", payload, 409)

    def test_visits(self):
        now = datetime.now(UTC)
        self.as_role("programer")
        session = self.call(
            "clinic-sessions",
            dict(
                starts_at=now.isoformat(), ends_at=(now + timedelta(hours=2)).isoformat(), quota=1
            ),
            201,
        )
        data = dict(patient_id=self.patient, session_id=session["id"], kind="pickup")
        visit = self.call("schedules", data, 201)
        queue = self.call("dashboard")["today_appointments"]
        self.assertEqual(queue[0]["id"], visit["id"])
        self.assertEqual(queue[0]["patient_id"], self.patient)
        self.call("schedules", data, 409)
        self.call("schedules/" + visit["id"] + "/cancel", dict(expected_version=1))
        self.call("schedules", data, 201)
        self.call("clinic-sessions/" + session["id"] + "/cancel", dict(expected_version=1))
        self.as_role("pasien")
        visits = self.call("schedules/me")["patients"][0]["appointments"]
        self.assertEqual([v["status"] for v in visits], ["cancelled", "cancelled"])

    def test_prescription(self):
        today = datetime.now(WIB).date()
        path = "patients/" + self.patient + "/treatments"
        start = dict(start_date=str(today), decision_reference="fixture", phase="fixture")
        self.as_role("programer")
        self.call(path, start, 403)
        self.as_role("dokter")
        episode = self.call(path, start, 201)
        regimen = dict(
            medication_id=self.drug,
            dose="fixture",
            unit="fixture",
            times=["00:00", "01:00"],
            start_date=str(today),
            end_date=str(today + timedelta(days=1)),
        )
        rx = self.call("treatments/" + episode["id"] + "/prescriptions", regimen, 201)
        self.as_role("pasien")
        rows = self.call("schedules/me")["patients"][0]["schedules"]
        self.assertEqual(len(rows), 4)
        dose = next(
            r for r in rows if r["start_date"] == str(today) and r["intake_time"] == "00:00:00"
        )
        payload = dict(schedule_id=dose["id"], confirmation_date=str(today), status="diminum")
        self.call("medication-adherence/confirmations", payload)
        self.call("medication-adherence/confirmations", payload, 409)
        self.as_role("dokter")
        path = "prescriptions/" + rx["id"]
        self.call(path, dict(expected_version=1, prescription=regimen), method="PATCH")
        self.call(path + "/discontinue", dict(expected_version=2))
        self.as_role("pasien")
        self.assertFalse(self.call("dashboard")["doses"])

    def test_complaints(self):
        data = dict(purpose="complaint", patient_id=self.patient)
        sim = self.call("agent/threads", dict(data, simulation=True), 201)
        self.assertIsNone(
            self.call("agent/chat", dict(thread_id=sim["id"], message="fixture"))["complaint_id"]
        )
        thread = self.call("agent/threads", data, 201)
        chat = dict(thread_id=thread["id"], message="fixture")
        headers = {"Idempotency-Key": "fixture"}
        reply = self.call("agent/chat", chat, headers=headers)
        self.call("agent/chat", chat, 409, headers=headers)
        self.call("complaints/" + reply["complaint_id"])
        self.as_role("dokter")
        self.call("agent/chat", chat, 404)
        inbox = self.call("notifications")
        self.assertEqual(inbox["unread_count"], 1)
        path = "notifications/" + inbox["items"][0]["id"]
        self.call(path, method="PATCH")
        self.assertEqual(self.call("notifications")["unread_count"], 0)
        self.as_role("pasien")
        self.call(path, method="PATCH", code=404)

    def test_unlink(self):
        self.as_role("dokter")
        path = "patients/" + self.patient + "/caregivers"
        caregiver = str(self.roles["pendamping"].id)
        self.call(path, dict(caregiver_user_id=caregiver), 201)
        self.as_role("pendamping")
        thread = self.call("agent/threads", dict(purpose="complaint", patient_id=self.patient), 201)
        self.call("dashboard?patient_id=" + self.patient)
        self.as_role("dokter")
        self.call(path + "/" + caregiver, method="DELETE", code=204)
        self.as_role("pendamping")
        self.call("agent/chat", dict(thread_id=thread["id"], message="fixture"), 404)
        self.call("dashboard?patient_id=" + self.patient, code=404)

    def test_resume(self):
        from types import SimpleNamespace
        from unittest.mock import patch

        self.as_role("dokter")
        thread = self.call("agent/threads", dict(purpose="guideline"), 201)
        interrupt = SimpleNamespace(
            value={"actions": [dict(name="lookup_guideline", args={"question": "fixture"})]}
        )
        with patch(
            "routes.agent.invoke_graph",
            side_effect=[
                {"__interrupt__": [interrupt]},
                {"messages": [SimpleNamespace(content="fixture")]},
            ],
        ):
            reply = self.call("agent/chat", dict(thread_id=thread["id"], message="fixture"))
            resume = dict(
                thread_id=thread["id"],
                expected_version=reply["version"],
                action_id=reply["action_id"],
                decision="approve",
            )
            self.call("agent/resume", dict(resume, expected_version=1), 409)
            self.call("agent/resume", resume)
            self.call("agent/resume", resume, 409)

    def test_account_scope(self):
        for role in ("pasien", "laboran", "admin", "pendamping", "dokter"):
            self.as_role(role)
            self.call("users", code=403)
            self.call(f"users/{self.roles['laboran'].id}/reset-password", {}, 403)
        self.as_role("programer")
        ids = {u["id"] for u in self.call("users")}
        self.assertEqual(ids, {str(self.roles[r].id) for r in ("pasien", "laboran")})
        for role in ("programer", "dokter", "pendamping", "admin", "foreign_lab", "foreign_patient"):
            path = f"users/{self.roles[role].id}"
            self.call(path, code=404)
            self.call(path + "/reset-password", {}, 404)
        payload = dict(username=str(uuid4()), full_name="Fixture", cluster_id=self.facility)
        for role in ("admin", "programer", "pendamping", "dokter", "pasien"):
            self.call("users", dict(payload, role=role), 422)
        other = str(self.roles["outsider"].cluster_id)
        self.call("users", dict(payload, role="laboran", cluster_id=other), 403)
        self.assertEqual(self.call("users?cluster_id=" + other), [])
        self.call("users", dict(payload, role="pasien", patient_id=self.patient), 409)
        self.call("users", dict(payload, role="pasien", patient_id=self.foreign_patient), 404)
        self.call(f"users/{self.roles['pasien'].id}/reset-password", {})

    def test_reset(self):
        self.as_role("programer")
        account = self.call(
            "users",
            dict(
                role="laboran",
                cluster_id=self.facility,
                username=str(uuid4()),
                full_name="fixture",
            ),
            201,
        )
        uid = account["user_id"]
        user = self.call("users/" + uid)
        self.assertNotIn("hashed_password", user)
        reset = self.call(f"users/{uid}/reset-password", {})
        self.client.cookies.clear()
        self.call(
            "auth/login",
            dict(username=user["username"], password=account["temporary_password"]),
            401,
        )
        self.call(
            "auth/login", dict(username=user["username"], password=reset["temporary_password"])
        )
        self.call("dashboard", code=403)
        self.call(
            "auth/password",
            dict(current_password=reset["temporary_password"], new_password="replacement-123"),
            204,
            "PATCH",
        )
        self.call("dashboard", code=401)

    def test_batch_and_rollback(self):
        self.as_role("laboran")
        now = datetime.now(WIB) - timedelta(minutes=10)
        item = dict(
            category="pagi",
            test_method="tcm",
            collected_date=str(now.date()),
            collected_time=str(now.time()),
            storage_method="refrigerator",
            origin_cluster_id=self.facility,
            examining_cluster_id=self.facility,
        )
        data = dict(
            patient=dict(name="new fixture"),
            screening={},
            specimens=[item, dict(item, collected_date=str(now.date() + timedelta(days=2)))],
        )
        headers = {"Idempotency-Key": "registration"}
        self.call("specimens/registration", data, 422, headers=headers)
        self.assertEqual(len(self.call("patients")), 1)
        data["specimens"][1]["collected_date"] = str((now - timedelta(days=1)).date())
        rows = self.call("specimens/registration", data, 201, headers=headers)["specimens"]
        self.assertNotEqual(rows[0]["collected_at"], rows[1]["collected_at"])
        payload = dict(specimen_ids=[r["id"] for r in rows])
        batch = self.call("sample-batches/proposals", payload)
        self.call("sample-batches/proposals", payload, 409)
        path = "sample-batches/" + batch["id"]
        self.call(path + "/approval", dict(approved=True))
        self.call(path + "/dispatch", {})
        self.call(path + "/dispatch", {})
        path = "specimens/" + rows[0]["id"]
        self.call(path + "/receive", {})
        self.call(
            path + "/eligibility",
            dict(
                eligible=False,
                container_intact=False,
                label_match=True,
                sufficient_volume=True,
                storage_compliant=True,
                rejection_reason="fixture",
            ),
        )
        self.call(path + "/recollection", dict(reason="fixture"))
        self.call(path + "/start-testing", {}, 409)
        self.call(
            "sample-plans/quota", dict(quota_date=str(now.date()), daily_limit=0), method="PUT"
        )
        self.assertEqual(
            self.call("sample-plans/quota?plan_date=" + str(now.date()))["daily_limit"], 0
        )
        self.call("sample-plans/daily/generate?plan_date=" + str(now.date()), {})

    def test_scope(self):
        self.as_role("admin")
        self.call("patients", code=403)
        self.as_role("dokter")
        self.call("patients/" + self.patient)
        self.as_role("outsider")
        self.call("patients/" + self.patient, code=404)
        self.assertEqual([p["id"] for p in self.call("patients")], [self.foreign_patient])
        self.as_role("laboran")
        self.call("patients/" + self.patient + "/treatments", code=403)
        self.as_role("dokter")
        self.call("guidelines/query", {}, 422)
        self.call("guidelines/query", dict(question="fixture"))
        self.call("case-summaries/patients/" + self.patient, {})
        self.as_role("pasien")
        self.call("reminders/me")
        self.call("medication-adherence/patients/" + self.patient)
        self.call("auth/logout", {}, 403, headers={"origin": "https://untrusted.invalid"})

    def test_patient_registration(self):
        self.as_role("programer")
        data = dict(name="Fixture 2", gender="L", national_id="0" * 16)
        patient = self.call("patients", data, 201)
        self.call("patients", data, 409)
        self.assertNotIn("national_id", self.call("patients?search=Fixture%202")[0])
        self.call("patients/" + patient["id"], dict(clinical_status="fixture"), 422, "PATCH")
        self.as_role("pasien")
        self.call("patients/" + patient["id"], code=404)
        self.as_role("programer")
        self.assertEqual([p["id"] for p in self.call("patients?unlinked=true")], [patient["id"]])
        self.call(
            "users",
            dict(
                username=str(uuid4()),
                role="pasien",
                full_name="fixture",
                cluster_id=self.facility,
                patient_id=patient["id"],
            ),
            201,
        )
        self.assertEqual(self.call("patients?unlinked=true"), [])
