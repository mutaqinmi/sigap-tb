# SIGAP-TB Agent

Agen terminal berbasis LangGraph dengan persetujuan human-in-the-loop.

## Persyaratan

- Python 3.14
- [uv](https://docs.astral.sh/uv/)
- Google API key untuk Gemini

## Menjalankan

1. Masuk ke folder agen:

   ```bash
   cd agent
   ```

2. Instal `uv` bila belum tersedia:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

3. Isi `.env` dari `.env.example`:

   ```bash
   cp .env.example .env
   ```

   Lalu isi:

   ```env
   GOOGLE_API_KEY=API_KEY_ANDA
   ```

4. Sinkronkan dependensi dan jalankan:

   ```bash
   uv sync
   uv run python src/agent.py
   ```

Ketika agen menawarkan perintah terminal, ketik `y` untuk menyetujui atau `n` untuk menolak. Ketik `exit` atau `quit` untuk berhenti.

## API FastAPI

Jalankan API dari folder `apps/api`:

```bash
uv sync
uv run fastapi run app/main.py --host 0.0.0.0 --port 8000
```

Ambil access token melalui `POST /login`, lalu kirim token tersebut sebagai
`Authorization: Bearer <access_token>` saat memanggil:

```http
GET /specimens/{specimen_id}/qrcode
```

Endpoint ini memerlukan autentikasi dan mengembalikan QR code PNG yang berisi kode
singkat spesimen (`PG-XXXXXX` untuk `pagi` atau `SW-XXXXXX` untuk `sewaktu`),
bukan data pasien.

Spesimen baru dapat dibuat melalui `POST /api/v1/specimens` dengan `patient_id`,
`test_method` (`tcm` atau `mikroskopis`), `collected_date` (`YYYY-MM-DD`),
`collected_time` (`HH:MM:SS`), `storage_method` (`suhu_ruangan` atau
`refrigerator`), `category` (`pagi` atau `sewaktu`, menentukan prefix QR code),
`origin_cluster_id`, `examining_cluster_id`, dan `notes`.
Tanggal dan waktu pengambilan diperlakukan sebagai waktu WIB (UTC+07:00).
Respons menyertakan UUID spesimen dan isi QR code; ambil data spesimen dengan
`GET /api/v1/specimens/{specimen_id}` dan PNG QR-nya dengan
`GET /api/v1/specimens/{specimen_id}/qrcode`.

Registrasi Laboran yang menggabungkan data pasien, skrining awal, dan satu atau
dua spesimen dilakukan dalam satu permintaan ke `POST /api/v1/specimens/registration`.
Payload mencakup `patient` (ID opsional untuk pasien lama, nama, gender, tanggal lahir,
nomor HP), `screening` (diabetes melitus, status HIV, merokok, perokok pasif, dan
riwayat minum obat TB sebelumnya; masing-masing `ya`, `tidak`, atau
`tidak_diketahui`; tanggal terakhir minum obat TB dan keluhan akhir-akhir ini bersifat
opsional), `categories` (`pagi` dan/atau `sewaktu`),
metode uji, tanggal/waktu pengambilan, metode simpan, `origin_cluster_id`,
`examining_cluster_id`, dan `notes`. Faskes pemeriksa wajib sama dengan fasilitas
Laboran yang sedang login.

Laboran dapat melihat antrean spesimen fasilitasnya melalui `GET /api/v1/specimens`.
Urutan antrean mengikuti batas simpan terdekat. `GET /api/v1/specimens/{id}/eligibility`
memeriksa data spesimen dan menampilkan status kedaluwarsa (`null` bila waktu simpan
tidak diketahui) serta sisa waktu. Catat keputusan kelayakan laboran melalui
`POST /api/v1/specimens/{id}/eligibility` dengan `eligible` dan `rejection_reason`
bila tidak layak. Keputusan disimpan sebagai riwayat pemeriksaan dan dicatat dalam
audit log; spesimen yang melewati batas simpan tidak dapat disetujui layak.

Batas awal mengikuti ringkasan validasi lapangan: 24 jam pada suhu ruang dan 7 hari
dalam lemari es sejak waktu pengambilan. Nilai ini perlu dikonfirmasi terhadap SOP
sebelum dipakai sebagai aturan produksi.

Draft laporan dibuat dari hasil pemeriksaan yang tersimpan:

```http
POST /api/v1/reports/drafts
Content-Type: application/json

{"test_result_id": "<UUID hasil pemeriksaan>"}
```

Kolom hasil pemeriksaan disalin langsung ke `test_reports` bersama referensi
`source_test_result_id`. AI dapat memperbarui teks draft tanpa mengubah salinan
hasil pemeriksaan tersebut melalui:

```http
PUT /api/v1/reports/{report_id}
Content-Type: application/json

{"ai_draft": "<teks draft hasil penyuntingan AI>"}
```

PUT hanya dapat mengubah laporan yang belum final. Persetujuan akhir tetap dilakukan
melalui `POST /api/v1/reports/{report_id}/approval`.

## Database migrations

The API uses Alembic for database schema migrations. PostgreSQL stays on the
internal Docker Compose network; run migration commands through a one-off API
container from the repository root.

The synchronous SQLAlchemy engine and `get_db` session dependency are available
from `app.core.databases.engine`. Inject `get_db` into routes with FastAPI's
`Depends`; use Alembic for schema changes rather than creating tables at API
startup.

Create a revision after changing the SQLAlchemy models:

```bash
docker compose run --build --rm \
  -v "$PWD/apps/api/alembic/versions:/app/alembic/versions" \
  api alembic revision --autogenerate -m "describe the schema change"
```

Review the generated file in `apps/api/alembic/versions/` before applying it.
Autogeneration does not detect database triggers or seed data, so add trigger
operations to the migration manually when needed and keep seed data separate.

Apply pending revisions:

```bash
docker compose run --build --rm api alembic upgrade head
```

The root `.env` must provide `POSTGRES_USER`, `POSTGRES_PASSWORD`, and
`POSTGRES_DB`. Compose starts the database dependency and passes its internal
connection URL to the API container.

If the database already has tables (for example, from importing `db.sql`),
inspect the generated revision carefully before applying it. An initial
migration intended for an empty database may not be appropriate for an
already-initialized database.