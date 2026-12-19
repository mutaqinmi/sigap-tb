-- ============================================================================
--  SIGAP-TB  |  Skema database PostgreSQL (versi 13+)
-- ============================================================================
--  Cara import (psql):
--      psql -U postgres -f sigap_tb.sql
--
--  Kalau database sudah dibuat lewat pgAdmin/DBeaver, hapus 2 baris di bawah
--  ("CREATE DATABASE" dan "\c"), lalu jalankan sisanya di database tujuan.
-- ============================================================================

-- CREATE DATABASE sigap_tb ENCODING 'UTF8';
-- \c sigap_tb

BEGIN;

-- gen_random_uuid() sudah bawaan PostgreSQL 13+, extension ini hanya cadangan
-- untuk versi lama.
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TYPE cluster_type       AS ENUM ('puskesmas', 'rumah_sakit', 'laboratorium', 'dinkes');
CREATE TYPE user_role          AS ENUM ('admin', 'dokter', 'laboran', 'pasien');
CREATE TYPE gender      AS ENUM ('L', 'P');
CREATE TYPE specimen_status    AS ENUM (
    'dikumpulkan',      -- QR sudah digenerate, sampel diambil
    'dalam_perjalanan', -- menuju laboratorium
    'diterima',         -- sudah discan laboran
    'layak',
    'tidak_layak',
    'diuji',
    'selesai'
);
CREATE TYPE test_method         AS ENUM ('tcm', 'bta', 'kultur', 'lainnya');
CREATE TYPE test_result_status     AS ENUM ('positif', 'negatif', 'rif_resisten', 'trace', 'invalid');
CREATE TYPE report_status     AS ENUM ('draft', 'diedit', 'final');
CREATE TYPE intake_confirmation_status  AS ENUM ('diminum', 'terlewat', 'ditunda');
CREATE TYPE change_request_status   AS ENUM ('menunggu', 'disetujui', 'ditolak');
CREATE TYPE referral_status     AS ENUM ('diajukan', 'diproses', 'diterima', 'selesai', 'ditolak');
CREATE TYPE ai_target          AS ENUM ('pasien', 'dokter');
CREATE TYPE ai_type           AS ENUM ('saran_keluhan', 'ringkasan_dokter', 'draft_laporan');

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TABLE clusters (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        VARCHAR(150)  NOT NULL,
    type        cluster_type  NOT NULL,
    address      TEXT,
    phone_number     VARCHAR(20),
    created_at  TIMESTAMPTZ   NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE users (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cluster_id       UUID REFERENCES clusters(id) ON DELETE SET NULL,
    role             user_role    NOT NULL,
    username         VARCHAR(50)  NOT NULL UNIQUE,
    email            VARCHAR(150) UNIQUE,
    full_name     VARCHAR(150) NOT NULL,
    hashed_password  VARCHAR(255) NOT NULL,
    is_active        BOOLEAN      NOT NULL DEFAULT TRUE,
    last_login_at    TIMESTAMPTZ,
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ  NOT NULL DEFAULT now(),
    deleted_at       TIMESTAMPTZ,
    -- dokter dan laboran wajib tergabung dalam sebuah kluster
    CONSTRAINT ck_users_cluster_required_for_staff
        CHECK (role IN ('admin', 'pasien') OR cluster_id IS NOT NULL)
);
CREATE INDEX ix_users_cluster_id ON users(cluster_id);
CREATE INDEX ix_users_role    ON users(role);

CREATE TABLE patients (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id        UUID UNIQUE REFERENCES users(id) ON DELETE SET NULL,
    cluster_id     UUID REFERENCES clusters(id) ON DELETE SET NULL,
    medical_record_number VARCHAR(30) UNIQUE,
    national_id    VARCHAR(255) UNIQUE,  -- disarankan dienkripsi di level aplikasi
    name           VARCHAR(150) NOT NULL,
    date_of_birth  DATE,
    gender  gender,
    address         TEXT,
    phone_number          VARCHAR(20),
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    deleted_at     TIMESTAMPTZ
);
CREATE INDEX ix_patients_cluster_id ON patients(cluster_id);
CREATE INDEX ix_patients_name    ON patients(name);

CREATE TABLE specimens (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    qr_code           VARCHAR(64)      NOT NULL UNIQUE,
    patient_id         UUID             NOT NULL REFERENCES patients(id),
    cluster_id        UUID             REFERENCES clusters(id) ON DELETE SET NULL,
    created_by_id       UUID             REFERENCES users(id) ON DELETE SET NULL,
    received_by_id     UUID             REFERENCES users(id) ON DELETE SET NULL,
    status            specimen_status  NOT NULL DEFAULT 'dikumpulkan',
    collected_at    TIMESTAMPTZ      NOT NULL DEFAULT now(),
    lab_received_at   TIMESTAMPTZ,
    storage_deadline_at   TIMESTAMPTZ,
    notes           TEXT,
    created_at        TIMESTAMPTZ      NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ      NOT NULL DEFAULT now(),
    deleted_at        TIMESTAMPTZ,
    CONSTRAINT ck_specimens_lab_received_after_collection
        CHECK (lab_received_at IS NULL OR lab_received_at >= collected_at)
);
CREATE INDEX ix_specimens_patient_id ON specimens(patient_id);
CREATE INDEX ix_specimens_status ON specimens(status);
CREATE INDEX ix_specimens_storage_deadline_at  ON specimens(storage_deadline_at);

CREATE TABLE specimen_eligibility_checks (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    specimen_id   UUID        NOT NULL UNIQUE REFERENCES specimens(id) ON DELETE CASCADE,
    eligible         BOOLEAN     NOT NULL,
    rejection_reason  TEXT,
    checked_by_id UUID       REFERENCES users(id) ON DELETE SET NULL,
    checked_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ck_specimen_eligibility_rejection_reason CHECK (eligible OR rejection_reason IS NOT NULL)
);

CREATE TABLE test_results (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    specimen_id    UUID           NOT NULL REFERENCES specimens(id) ON DELETE CASCADE,
    method         test_method     NOT NULL,
    result          test_result_status NOT NULL,
    value          VARCHAR(100),   -- misal skala BTA (+1, +2) atau catatan angka
    notes        TEXT,
    entered_by_id   UUID           REFERENCES users(id) ON DELETE SET NULL,
    tested_at       TIMESTAMPTZ    NOT NULL DEFAULT now(),
    created_at     TIMESTAMPTZ    NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ    NOT NULL DEFAULT now()
);
CREATE INDEX ix_test_results_specimen_id ON test_results(specimen_id);

CREATE TABLE ai_logs (
    id          BIGSERIAL PRIMARY KEY,
    log_type       ai_type     NOT NULL,
    user_id     UUID         REFERENCES users(id) ON DELETE SET NULL,
    model       VARCHAR(100),
    input       TEXT         NOT NULL,  -- sebaiknya sudah dianonimkan
    output      TEXT,
    error       TEXT,
    latency_ms  INTEGER,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX ix_ai_logs_log_type   ON ai_logs(log_type);
CREATE INDEX ix_ai_logs_created_at ON ai_logs(created_at);

CREATE TABLE test_reports (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    specimen_id    UUID           NOT NULL UNIQUE REFERENCES specimens(id) ON DELETE CASCADE,
    ai_draft       TEXT,
    final_content      TEXT,
    status         report_status NOT NULL DEFAULT 'draft',
    ai_log_id      BIGINT         REFERENCES ai_logs(id) ON DELETE SET NULL,
    edited_by_id    UUID           REFERENCES users(id) ON DELETE SET NULL,
    approved_by_id UUID           REFERENCES users(id) ON DELETE SET NULL,
    approved_at   TIMESTAMPTZ,
    created_at     TIMESTAMPTZ    NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ    NOT NULL DEFAULT now(),
    -- laporan final wajib punya isi dan penyetuju
    CONSTRAINT ck_test_reports_final_approval
        CHECK (status <> 'final' OR (final_content IS NOT NULL AND approved_by_id IS NOT NULL))
);

CREATE TABLE medication_schedules (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id      UUID         NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    doctor_id      UUID         REFERENCES users(id) ON DELETE SET NULL,
    medication_name      VARCHAR(150) NOT NULL,
    dose            VARCHAR(100),
    intake_time      TIME         NOT NULL,
    start_date  DATE         NOT NULL,
    end_date DATE,
    is_active          BOOLEAN      NOT NULL DEFAULT TRUE,
    notes        TEXT,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT ck_medication_schedules_end_date
        CHECK (end_date IS NULL OR end_date >= start_date)
);
CREATE INDEX ix_medication_schedules_patient_id ON medication_schedules(patient_id);

CREATE TABLE medication_intake_confirmations (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    schedule_id        UUID               NOT NULL REFERENCES medication_schedules(id) ON DELETE CASCADE,
    confirmation_date DATE               NOT NULL,
    status           intake_confirmation_status  NOT NULL,
    confirmed_at  TIMESTAMPTZ        NOT NULL DEFAULT now(),
    notes          TEXT,
    UNIQUE (schedule_id, confirmation_date)
);

CREATE TABLE medication_schedule_change_requests (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    schedule_id      UUID             NOT NULL REFERENCES medication_schedules(id) ON DELETE CASCADE,
    requested_by_id  UUID             REFERENCES users(id) ON DELETE SET NULL,
    new_time       TIME,
    new_date   DATE,
    reason         TEXT             NOT NULL,
    status         change_request_status NOT NULL DEFAULT 'menunggu',
    reviewed_by_id  UUID             REFERENCES users(id) ON DELETE SET NULL,
    reviewed_at    TIMESTAMPTZ,
    doctor_notes TEXT,
    created_at     TIMESTAMPTZ      NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ      NOT NULL DEFAULT now(),
    CONSTRAINT ck_schedule_change_request_content CHECK (new_time IS NOT NULL OR new_date IS NOT NULL)
);
CREATE INDEX ix_schedule_change_requests_status ON medication_schedule_change_requests(status);

CREATE TABLE complaints (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id   UUID        NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    content         TEXT        NOT NULL,
    read_by_doctor_at TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_complaints_patient_id ON complaints(patient_id);

CREATE TABLE ai_suggestions (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    complaint_id  UUID        NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    target_audience       ai_target   NOT NULL,  -- 'pasien' = saran, 'dokter' = ringkasan
    content         TEXT        NOT NULL,
    model       VARCHAR(100),
    ai_log_id   BIGINT      REFERENCES ai_logs(id) ON DELETE SET NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (complaint_id, target_audience)
);

CREATE TABLE referrals (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id      UUID           NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    doctor_id      UUID           REFERENCES users(id) ON DELETE SET NULL,
    destination_facility  VARCHAR(150)   NOT NULL,
    reason         TEXT,
    status         referral_status NOT NULL DEFAULT 'diajukan',
    notes        TEXT,
    created_at     TIMESTAMPTZ    NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ    NOT NULL DEFAULT now()
);
CREATE INDEX ix_referrals_patient_id ON referrals(patient_id);
CREATE INDEX ix_referrals_status ON referrals(status);

CREATE TABLE revoked_tokens (
    jti         VARCHAR(36) PRIMARY KEY,
    expires_at  TIMESTAMPTZ NOT NULL
);
CREATE INDEX ix_revoked_tokens_expires_at ON revoked_tokens(expires_at);

CREATE TABLE audit_logs (
    id          BIGSERIAL PRIMARY KEY,
    user_id     UUID         REFERENCES users(id) ON DELETE SET NULL,
    action        VARCHAR(50)  NOT NULL,   -- create / update / delete / login / dst
    table_name       VARCHAR(80)  NOT NULL,
    record_id   VARCHAR(64),
    old_data   JSONB,
    new_data   JSONB,
    ip_address  INET,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX ix_audit_logs_table_record ON audit_logs(table_name, record_id);
CREATE INDEX ix_audit_logs_user_id         ON audit_logs(user_id);

DO $$
DECLARE
    t TEXT;
BEGIN
    FOR t IN
        SELECT table_name
        FROM information_schema.columns
        WHERE table_schema = 'public' AND column_name = 'updated_at'
    LOOP
        EXECUTE format(
            'CREATE TRIGGER trg_%I_updated_at BEFORE UPDATE ON %I
             FOR EACH ROW EXECUTE FUNCTION set_updated_at()', t, t);
    END LOOP;
END $$;

INSERT INTO clusters (name, type, address) VALUES
    ('Laboratorium Contoh', 'laboratorium', 'Isi alamat'),
    ('Puskesmas Contoh',    'puskesmas',    'Isi alamat');

-- Akun demo; ganti hashed_password dengan hash masing-masing sebelum dipakai
-- di luar lingkungan lokal.
INSERT INTO users (
    cluster_id, role, username, email, full_name, hashed_password
) VALUES
    (
        (SELECT id FROM clusters WHERE name = 'Puskesmas Contoh'),
        'pasien', 'pasien.demo', 'pasien.demo@example.test',
        'Pasien Demo',
        '$argon2id$v=19$m=65536,t=3,p=4$g+QqO9myhc++1ejFHIakoA$G8Koc0YRrwqJ0OUIpk2LHthCozITEoJw5Ao2Ifv3eGg'
    ),
    (
        (SELECT id FROM clusters WHERE name = 'Puskesmas Contoh'),
        'dokter', 'dokter.demo', 'dokter.demo@example.test',
        'Dokter Demo',
        '$argon2id$v=19$m=65536,t=3,p=4$g+QqO9myhc++1ejFHIakoA$G8Koc0YRrwqJ0OUIpk2LHthCozITEoJw5Ao2Ifv3eGg'
    ),
    (
        (SELECT id FROM clusters WHERE name = 'Laboratorium Contoh'),
        'laboran', 'laboran.demo', 'laboran.demo@example.test',
        'Laboran Demo',
        '$argon2id$v=19$m=65536,t=3,p=4$g+QqO9myhc++1ejFHIakoA$G8Koc0YRrwqJ0OUIpk2LHthCozITEoJw5Ao2Ifv3eGg'
    );

INSERT INTO patients (user_id, cluster_id, name)
SELECT id, cluster_id, full_name
FROM users
WHERE username = 'pasien.demo';

COMMIT;