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

CREATE TYPE tipe_kluster       AS ENUM ('puskesmas', 'rumah_sakit', 'laboratorium', 'dinkes');
CREATE TYPE user_role          AS ENUM ('admin', 'dokter', 'laboran', 'pasien');
CREATE TYPE jenis_kelamin      AS ENUM ('L', 'P');
CREATE TYPE status_spesimen    AS ENUM (
    'dikumpulkan',      -- QR sudah digenerate, sampel diambil
    'dalam_perjalanan', -- menuju laboratorium
    'diterima',         -- sudah discan laboran
    'layak',
    'tidak_layak',
    'diuji',
    'selesai'
);
CREATE TYPE metode_uji         AS ENUM ('tcm', 'bta', 'kultur', 'lainnya');
CREATE TYPE hasil_uji_enum     AS ENUM ('positif', 'negatif', 'rif_resisten', 'trace', 'invalid');
CREATE TYPE status_laporan     AS ENUM ('draft', 'diedit', 'final');
CREATE TYPE status_konfirmasi  AS ENUM ('diminum', 'terlewat', 'ditunda');
CREATE TYPE status_pengajuan   AS ENUM ('menunggu', 'disetujui', 'ditolak');
CREATE TYPE status_rujukan     AS ENUM ('diajukan', 'diproses', 'diterima', 'selesai', 'ditolak');
CREATE TYPE ai_target          AS ENUM ('pasien', 'dokter');
CREATE TYPE ai_jenis           AS ENUM ('saran_keluhan', 'ringkasan_dokter', 'draft_laporan');

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TABLE klusters (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nama        VARCHAR(150)  NOT NULL,
    tipe        tipe_kluster  NOT NULL,
    alamat      TEXT,
    no_telp     VARCHAR(20),
    created_at  TIMESTAMPTZ   NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE users (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kluster_id       UUID REFERENCES klusters(id) ON DELETE SET NULL,
    role             user_role    NOT NULL,
    username         VARCHAR(50)  NOT NULL UNIQUE,
    email            VARCHAR(150) UNIQUE,
    nama_lengkap     VARCHAR(150) NOT NULL,
    hashed_password  VARCHAR(255) NOT NULL,
    is_active        BOOLEAN      NOT NULL DEFAULT TRUE,
    last_login_at    TIMESTAMPTZ,
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ  NOT NULL DEFAULT now(),
    deleted_at       TIMESTAMPTZ,
    -- dokter dan laboran wajib tergabung dalam sebuah kluster
    CONSTRAINT chk_users_kluster
        CHECK (role IN ('admin', 'pasien') OR kluster_id IS NOT NULL)
);
CREATE INDEX idx_users_kluster ON users(kluster_id);
CREATE INDEX idx_users_role    ON users(role);

CREATE TABLE pasien (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id        UUID UNIQUE REFERENCES users(id) ON DELETE SET NULL,
    kluster_id     UUID REFERENCES klusters(id) ON DELETE SET NULL,
    no_rekam_medis VARCHAR(30) UNIQUE,
    nik            VARCHAR(255) UNIQUE,  -- disarankan dienkripsi di level aplikasi
    nama           VARCHAR(150) NOT NULL,
    tanggal_lahir  DATE,
    jenis_kelamin  jenis_kelamin,
    alamat         TEXT,
    no_hp          VARCHAR(20),
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    deleted_at     TIMESTAMPTZ
);
CREATE INDEX idx_pasien_kluster ON pasien(kluster_id);
CREATE INDEX idx_pasien_nama    ON pasien(nama);

CREATE TABLE spesimen (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kode_qr           VARCHAR(64)      NOT NULL UNIQUE,
    pasien_id         UUID             NOT NULL REFERENCES pasien(id),
    kluster_id        UUID             REFERENCES klusters(id) ON DELETE SET NULL,
    dibuat_oleh       UUID             REFERENCES users(id) ON DELETE SET NULL,
    diterima_oleh     UUID             REFERENCES users(id) ON DELETE SET NULL,
    status            status_spesimen  NOT NULL DEFAULT 'dikumpulkan',
    dikumpulkan_at    TIMESTAMPTZ      NOT NULL DEFAULT now(),
    diterima_lab_at   TIMESTAMPTZ,
    batas_simpan_at   TIMESTAMPTZ,
    catatan           TEXT,
    created_at        TIMESTAMPTZ      NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ      NOT NULL DEFAULT now(),
    deleted_at        TIMESTAMPTZ,
    CONSTRAINT chk_spesimen_waktu
        CHECK (diterima_lab_at IS NULL OR diterima_lab_at >= dikumpulkan_at)
);
CREATE INDEX idx_spesimen_pasien ON spesimen(pasien_id);
CREATE INDEX idx_spesimen_status ON spesimen(status);
CREATE INDEX idx_spesimen_batas  ON spesimen(batas_simpan_at);

CREATE TABLE pemeriksaan_kelayakan (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    spesimen_id   UUID        NOT NULL UNIQUE REFERENCES spesimen(id) ON DELETE CASCADE,
    layak         BOOLEAN     NOT NULL,
    alasan_tolak  TEXT,
    diperiksa_oleh UUID       REFERENCES users(id) ON DELETE SET NULL,
    diperiksa_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_alasan_tolak CHECK (layak OR alasan_tolak IS NOT NULL)
);

CREATE TABLE hasil_uji (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    spesimen_id    UUID           NOT NULL REFERENCES spesimen(id) ON DELETE CASCADE,
    metode         metode_uji     NOT NULL,
    hasil          hasil_uji_enum NOT NULL,
    nilai          VARCHAR(100),   -- misal skala BTA (+1, +2) atau catatan angka
    catatan        TEXT,
    diinput_oleh   UUID           REFERENCES users(id) ON DELETE SET NULL,
    diuji_at       TIMESTAMPTZ    NOT NULL DEFAULT now(),
    created_at     TIMESTAMPTZ    NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ    NOT NULL DEFAULT now()
);
CREATE INDEX idx_hasil_uji_spesimen ON hasil_uji(spesimen_id);

CREATE TABLE ai_logs (
    id          BIGSERIAL PRIMARY KEY,
    jenis       ai_jenis     NOT NULL,
    user_id     UUID         REFERENCES users(id) ON DELETE SET NULL,
    model       VARCHAR(100),
    input       TEXT         NOT NULL,  -- sebaiknya sudah dianonimkan
    output      TEXT,
    error       TEXT,
    latency_ms  INTEGER,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX idx_ai_logs_jenis   ON ai_logs(jenis);
CREATE INDEX idx_ai_logs_created ON ai_logs(created_at);

CREATE TABLE laporan_hasil (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    spesimen_id    UUID           NOT NULL UNIQUE REFERENCES spesimen(id) ON DELETE CASCADE,
    draft_ai       TEXT,
    isi_final      TEXT,
    status         status_laporan NOT NULL DEFAULT 'draft',
    ai_log_id      BIGINT         REFERENCES ai_logs(id) ON DELETE SET NULL,
    diedit_oleh    UUID           REFERENCES users(id) ON DELETE SET NULL,
    disetujui_oleh UUID           REFERENCES users(id) ON DELETE SET NULL,
    disetujui_at   TIMESTAMPTZ,
    created_at     TIMESTAMPTZ    NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ    NOT NULL DEFAULT now(),
    -- laporan final wajib punya isi dan penyetuju
    CONSTRAINT chk_laporan_final
        CHECK (status <> 'final' OR (isi_final IS NOT NULL AND disetujui_oleh IS NOT NULL))
);

CREATE TABLE jadwal_pengobatan (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pasien_id      UUID         NOT NULL REFERENCES pasien(id) ON DELETE CASCADE,
    dokter_id      UUID         REFERENCES users(id) ON DELETE SET NULL,
    nama_obat      VARCHAR(150) NOT NULL,
    dosis          VARCHAR(100),
    jam_minum      TIME         NOT NULL,
    tanggal_mulai  DATE         NOT NULL,
    tanggal_selesai DATE,
    aktif          BOOLEAN      NOT NULL DEFAULT TRUE,
    catatan        TEXT,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT chk_jadwal_tanggal
        CHECK (tanggal_selesai IS NULL OR tanggal_selesai >= tanggal_mulai)
);
CREATE INDEX idx_jadwal_pasien ON jadwal_pengobatan(pasien_id);

CREATE TABLE konfirmasi_minum_obat (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    jadwal_id        UUID               NOT NULL REFERENCES jadwal_pengobatan(id) ON DELETE CASCADE,
    tanggal          DATE               NOT NULL,
    status           status_konfirmasi  NOT NULL,
    dikonfirmasi_at  TIMESTAMPTZ        NOT NULL DEFAULT now(),
    catatan          TEXT,
    UNIQUE (jadwal_id, tanggal)
);

CREATE TABLE pengajuan_perubahan_jadwal (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    jadwal_id      UUID             NOT NULL REFERENCES jadwal_pengobatan(id) ON DELETE CASCADE,
    diajukan_oleh  UUID             REFERENCES users(id) ON DELETE SET NULL,
    jam_baru       TIME,
    tanggal_baru   DATE,
    alasan         TEXT             NOT NULL,
    status         status_pengajuan NOT NULL DEFAULT 'menunggu',
    ditinjau_oleh  UUID             REFERENCES users(id) ON DELETE SET NULL,
    ditinjau_at    TIMESTAMPTZ,
    catatan_dokter TEXT,
    created_at     TIMESTAMPTZ      NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ      NOT NULL DEFAULT now(),
    CONSTRAINT chk_pengajuan_isi CHECK (jam_baru IS NOT NULL OR tanggal_baru IS NOT NULL)
);
CREATE INDEX idx_pengajuan_status ON pengajuan_perubahan_jadwal(status);

CREATE TABLE keluhan (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pasien_id   UUID        NOT NULL REFERENCES pasien(id) ON DELETE CASCADE,
    isi         TEXT        NOT NULL,
    dibaca_dokter_at TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_keluhan_pasien ON keluhan(pasien_id);

CREATE TABLE saran_ai (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    keluhan_id  UUID        NOT NULL REFERENCES keluhan(id) ON DELETE CASCADE,
    untuk       ai_target   NOT NULL,  -- 'pasien' = saran, 'dokter' = ringkasan
    isi         TEXT        NOT NULL,
    model       VARCHAR(100),
    ai_log_id   BIGINT      REFERENCES ai_logs(id) ON DELETE SET NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (keluhan_id, untuk)
);

CREATE TABLE rujukan (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pasien_id      UUID           NOT NULL REFERENCES pasien(id) ON DELETE CASCADE,
    dokter_id      UUID           REFERENCES users(id) ON DELETE SET NULL,
    faskes_tujuan  VARCHAR(150)   NOT NULL,
    alasan         TEXT,
    status         status_rujukan NOT NULL DEFAULT 'diajukan',
    catatan        TEXT,
    created_at     TIMESTAMPTZ    NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ    NOT NULL DEFAULT now()
);
CREATE INDEX idx_rujukan_pasien ON rujukan(pasien_id);
CREATE INDEX idx_rujukan_status ON rujukan(status);

CREATE TABLE revoked_tokens (
    jti         VARCHAR(36) PRIMARY KEY,
    expires_at  TIMESTAMPTZ NOT NULL
);
CREATE INDEX idx_revoked_expires ON revoked_tokens(expires_at);

CREATE TABLE audit_logs (
    id          BIGSERIAL PRIMARY KEY,
    user_id     UUID         REFERENCES users(id) ON DELETE SET NULL,
    aksi        VARCHAR(50)  NOT NULL,   -- create / update / delete / login / dst
    tabel       VARCHAR(80)  NOT NULL,
    record_id   VARCHAR(64),
    data_lama   JSONB,
    data_baru   JSONB,
    ip_address  INET,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX idx_audit_tabel_record ON audit_logs(tabel, record_id);
CREATE INDEX idx_audit_user         ON audit_logs(user_id);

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

INSERT INTO klusters (nama, tipe, alamat) VALUES
    ('Laboratorium Contoh', 'laboratorium', 'Isi alamat'),
    ('Puskesmas Contoh',    'puskesmas',    'Isi alamat');

-- Akun demo; ganti hashed_password dengan hash masing-masing sebelum dipakai
-- di luar lingkungan lokal.
INSERT INTO users (
    kluster_id, role, username, email, nama_lengkap, hashed_password
) VALUES
    (
        (SELECT id FROM klusters WHERE nama = 'Puskesmas Contoh'),
        'pasien', 'pasien.demo', 'pasien.demo@example.test',
        'Pasien Demo',
        '$argon2id$v=19$m=65536,t=3,p=4$g+QqO9myhc++1ejFHIakoA$G8Koc0YRrwqJ0OUIpk2LHthCozITEoJw5Ao2Ifv3eGg'
    ),
    (
        (SELECT id FROM klusters WHERE nama = 'Puskesmas Contoh'),
        'dokter', 'dokter.demo', 'dokter.demo@example.test',
        'Dokter Demo',
        '$argon2id$v=19$m=65536,t=3,p=4$g+QqO9myhc++1ejFHIakoA$G8Koc0YRrwqJ0OUIpk2LHthCozITEoJw5Ao2Ifv3eGg'
    ),
    (
        (SELECT id FROM klusters WHERE nama = 'Laboratorium Contoh'),
        'laboran', 'laboran.demo', 'laboran.demo@example.test',
        'Laboran Demo',
        '$argon2id$v=19$m=65536,t=3,p=4$g+QqO9myhc++1ejFHIakoA$G8Koc0YRrwqJ0OUIpk2LHthCozITEoJw5Ao2Ifv3eGg'
    );

INSERT INTO pasien (user_id, kluster_id, nama)
SELECT id, kluster_id, nama_lengkap
FROM users
WHERE username = 'pasien.demo';

COMMIT;