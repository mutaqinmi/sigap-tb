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
uv run fastapi run src/main.py --host 0.0.0.0 --port 8000
```

Ambil access token melalui `POST /login`, lalu kirim token tersebut sebagai
`Authorization: Bearer <access_token>` saat memanggil:

```http
GET /specimens/{specimen_id}/qrcode
```

Endpoint ini memerlukan autentikasi dan mengembalikan QR code PNG yang berisi
`SIGAP-TB:SPUTUM:{specimen_id}`. QR hanya memuat ID spesimen, bukan data pasien.