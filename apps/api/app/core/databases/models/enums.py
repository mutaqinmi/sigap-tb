from enum import Enum

from sqlalchemy import Enum as SqlEnum


class ClusterType(str, Enum):
    primary_care_center = "puskesmas"
    hospital = "rumah_sakit"
    laboratory = "laboratorium"
    health_department = "dinkes"


class UserRole(str, Enum):
    admin = "admin"
    doctor = "dokter"
    lab_technician = "laboran"
    tb_programmer = "programer"
    patient = "pasien"
    caregiver = "pendamping"


class Gender(str, Enum):
    L = "L"
    P = "P"


class ScreeningAnswer(str, Enum):
    yes = "ya"
    no = "tidak"
    unknown = "tidak_diketahui"


class SpecimenCategory(str, Enum):
    morning = "pagi"
    spot = "sewaktu"


class SpecimenStatus(str, Enum):
    collected = "dikumpulkan"
    in_transit = "dalam_perjalanan"
    received = "diterima"
    eligible = "layak"
    ineligible = "tidak_layak"
    tested = "diuji"
    completed = "selesai"


class TestMethod(str, Enum):
    tcm = "tcm"
    bta = "bta"
    kultur = "kultur"
    other = "lainnya"


class SpecimenTestMethod(str, Enum):
    tcm = "tcm"
    mikroskopis = "mikroskopis"


class SpecimenStorageMethod(str, Enum):
    room_temperature = "suhu_ruangan"
    refrigerator = "refrigerator"


class TestResultStatus(str, Enum):
    positive = "positif"
    negative = "negatif"
    rif_resistant = "rif_resisten"
    trace = "trace"
    invalid = "invalid"


class MycobacteriumTuberculosisIndication(str, Enum):
    detected = "terdeteksi"
    not_detected = "tidak terdeteksi"
    invalid = "tidak valid"


class TestResultQuantity(str, Enum):
    trace = "trace"
    very_low = "sangat_rendah"
    low = "rendah"
    medium = "sedang"
    high = "tinggi"


class RifampicinResistance(str, Enum):
    detected = "terdeteksi"
    indeterminate = "indeterminate"
    not_detected = "tidak terdeteksi"


class ReportStatus(str, Enum):
    submitted = "submitted"
    returned = "returned"
    draft = "draft"
    edited = "diedit"
    final = "final"


class IntakeConfirmationStatus(str, Enum):
    taken = "diminum"
    missed = "terlewat"
    postponed = "ditunda"


class ChangeRequestStatus(str, Enum):
    pending = "menunggu"
    approved = "disetujui"
    rejected = "ditolak"


class RecollectionStatus(str, Enum):
    pending = "menunggu"
    requested = "diminta"
    completed = "selesai"
    cancelled = "dibatalkan"


class DailyPlanStatus(str, Enum):
    draft = "draft"
    finalized = "final"


class SampleBatchStatus(str, Enum):
    proposed = "diusulkan"
    approved = "disetujui"
    dispatched = "dikirim"
    cancelled = "dibatalkan"


class ReferralStatus(str, Enum):
    submitted = "diajukan"
    processing = "diproses"
    received = "diterima"
    completed = "selesai"
    rejected = "ditolak"


class ComplaintStatus(str, Enum):
    new = "baru"
    triaged = "ditriase"
    escalated = "dieskalasi"
    follow_up = "follow_up"
    completed = "selesai"


class ComplaintTriageLevel(str, Enum):
    low = "rendah"
    medium = "sedang"
    high = "tinggi"
    emergency = "darurat"


class AdherenceMonitoringStatus(str, Enum):
    good = "baik"
    insufficient = "kurang"
    poor = "tidak_patuh"
    unknown = "tidak_diketahui"


class AiTarget(str, Enum):
    patient = "pasien"
    doctor = "dokter"


class AIType(str, Enum):
    complaint_suggestion = "saran_keluhan"
    doctor_summary = "ringkasan_dokter"
    report_draft = "draft_laporan"


def _enum(enum_class: type[Enum], name: str) -> SqlEnum:
    return SqlEnum(
        enum_class,
        name=name,
        values_callable=lambda members: [member.value for member in members],
    )
