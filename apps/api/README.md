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

Endpoint ini memerlukan autentikasi dan mengembalikan QR code PNG yang berisi
`SIGAP-TB:SPUTUM:{specimen_id}`. QR hanya memuat ID spesimen, bukan data pasien.

Spesimen baru dapat dibuat melalui `POST /api/v1/specimens` dengan `patient_id`,
`test_method` (`tcm` atau `mikroskopis`), `collected_date` (`YYYY-MM-DD`),
`collected_time` (`HH:MM:SS`), `storage_method` (`suhu_ruangan` atau
`refrigerator`), `origin_cluster_id`, `examining_cluster_id`, dan `notes`.
Tanggal dan waktu pengambilan diperlakukan sebagai waktu WIB (UTC+07:00).
Respons menyertakan UUID spesimen dan isi QR code; ambil data spesimen dengan
`GET /api/v1/specimens/{specimen_id}` dan PNG QR-nya dengan
`GET /api/v1/specimens/{specimen_id}/qrcode`.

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