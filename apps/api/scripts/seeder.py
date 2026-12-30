import sys
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.databases.engine import SessionLocal
from app.core.databases.models import (
    Cluster,
    ClusterType,
    Patient,
    User,
    UserRole,
)
from app.core.services.auth import hasher


def seed() -> dict:
    with SessionLocal() as db:
        facilities = []
        for name, address in (
            ("Puskesmas Harapan", "Jl. Kesehatan No. 1"),
            ("Puskesmas Mentari", "Jl. Mentari No. 2"),
        ):
            cluster = db.scalars(select(Cluster).where(Cluster.name == name)).first()
            if cluster is None:
                cluster = Cluster(
                    id=uuid4(),
                    name=name,
                    type=ClusterType.primary_care_center,
                    address=address,
                )
                db.add(cluster)
                db.flush()
            facilities.append(cluster)

        harapan, mentari = facilities

        accounts = (
            ("programer", "programer#123", "Programer Demo", UserRole.tb_programmer, mentari),
            ("laboran", "laboran#123", "Laboran Demo", UserRole.lab_technician, harapan),
            ("pasien", "pasien#123", "Pasien Demo", UserRole.patient, None),
        )

        seeded_users = {}
        for username, password, full_name, role, cluster in accounts:
            user = db.scalars(select(User).where(User.username == username)).first()
            if user is None:
                user = User(
                    id=uuid4(),
                    cluster_id=cluster.id if cluster else None,
                    role=role,
                    username=username,
                    full_name=full_name,
                    hashed_password=hasher.hash(password),
                    is_active=True,
                )
                db.add(user)
                db.flush()
            elif user.role != role:
                raise ValueError(f"{username} is already used by a different role")
            else:
                user.cluster_id = cluster.id if cluster else None
                user.full_name = full_name
                user.hashed_password = hasher.hash(password)
                user.is_active = True
                user.deleted_at = None
            seeded_users[username] = user

        patient = db.scalars(
            select(Patient).where(Patient.medical_record_number == "RM-DEMO-001")
        ).first()
        if patient is None:
            patient = Patient(
                id=uuid4(),
                cluster_id=harapan.id,
                medical_record_number="RM-DEMO-001",
                name="Pasien Demo",
                user_id=seeded_users["pasien"].id,
            )
            db.add(patient)
        elif patient.user_id not in (None, seeded_users["pasien"].id):
            raise ValueError("Demo patient is already linked to another user")
        else:
            patient.cluster_id = harapan.id
            patient.name = "Pasien Demo"
            patient.user_id = seeded_users["pasien"].id

        db.commit()
        return {
            "clusters": [cluster.name for cluster in facilities],
            "accounts": [
                {
                    "username": username,
                    "password": password,
                    "role": role.value,
                }
                for username, password, _, role, _ in accounts
            ],
            "patient_id": str(patient.id),
        }


if __name__ == "__main__":
    print(seed())
