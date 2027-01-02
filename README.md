# SIGAP-TB

**Sistem Integrasi Logistik Spesimen dan Pendampingan Pasien TBC**

SIGAP-TB menghubungkan pengelolaan spesimen TBC, pelaporan hasil pemeriksaan, dan pendampingan pasien selama terapi. Aplikasi web menyediakan tiga peran, yaitu Laboran, Programer TB, dan Pasien.

SIGAP-TB menerapkan *agentic AI* dengan pendekatan *Human-in-the-Loop* (HITL). Asisten dapat meminta klarifikasi, menelusuri pedoman, dan mengusulkan jadwal kunjungan. Programer TB meninjau keluhan, menentukan tindak lanjut, dan menyetujui waktu kunjungan sebelum sistem membuat janji.

## Key Features

- **Kelola akses** — Programer TB mengelola akun Pasien dan Laboran di fasilitasnya, termasuk membuat akun dan mengatur ulang kata sandi.
- **Registrasi dan pelacakan spesimen** — Laboran mencatat waktu pengambilan sampel pagi atau sewaktu, memindai kode QR, serta memantau antrean, pengiriman, dan riwayat status spesimen.
- **Penilaian kelayakan sampel** — Laboran mencatat hasil pemeriksaan kelayakan dan alasan penolakan. Sistem menyimpan riwayat penilaian.
- **Hasil Tes Cepat Molekuler (TCM)** — Laboran mengisi hasil terstruktur dan dapat melampirkan PDF dari mesin TCM. Untuk menyusun draf, `pypdf` mengekstrak teks dari PDF satu halaman. Sistem menampilkan baris hasil yang dikenali untuk dicocokkan dengan entri Laboran. Jika ekstraksi gagal, Laboran perlu memeriksa lampiran secara manual. Programer TB meninjau laporan sebelum publikasi.
- **Pendampingan pasien** — Pasien melihat jadwal kunjungan, menerima pengingat, mengonfirmasi konsumsi obat, dan menyampaikan keluhan.
- **Asisten Keluhan** — Asisten mengumpulkan informasi melalui percakapan dan mengirim ringkasan beserta pesan asli ke Programer TB. Informasi tambahan yang terkait dapat memperbarui laporan yang masih menunggu tinjauan.
- **Pedoman dan sumber rujukan** — Pencarian *Retrieval-Augmented Generation* (RAG) menggunakan dokumen aktif di PostgreSQL. Asisten Keluhan memprioritaskan PNPK dan Juknis Indonesia. Programer TB dapat memeriksa kutipan yang cocok dengan teks sumber. Jika tidak ada kutipan terverifikasi, aplikasi menandai keterbatasan itu.
- **Tindak lanjut** — Programer TB memilih **Perlu periksa** atau **Gawat darurat**. Pilihan pertama memicu pemeriksaan jadwal dan kuota. Jika tersedia, sistem mengusulkan sesi paling awal untuk disetujui atau ditolak. Jika pasien sudah memiliki kunjungan atau kuota tidak tersedia, Programer TB meninjau jadwal secara manual.
- **Autentikasi sesi** — API menggunakan JWT dalam cookie HttpOnly, membatasi akses berdasarkan peran dan fasilitas, serta mendukung pencabutan sesi.

Analisis klinis lintas data masih terbatas. Agen dapat membaca, antara lain, tanggal laporan laboratorium final, tanggal akhir resep aktif, dan status konfirmasi obat. Interpretasi otomatis hasil TCM, diagnosis, dan pemeriksaan interaksi obat belum tersedia. Lihat [cakupan dan batasan agen klinis](apps/api/CLINICAL_AGENT_IMPLEMENTATION.md).

## Tech Stack

| Layer | Teknologi |
| --- | --- |
| Frontend | Svelte 5, SvelteKit, TypeScript, Tailwind CSS, TanStack Query, Axios, Bun |
| Backend | Python 3.14, FastAPI, SQLAlchemy, Alembic |
| Database | PostgreSQL 19 dengan ekstensi pgvector |
| AI Agent | LangGraph, LangChain, Google Gemini, Gemini Embedding |
| Kontrak API | [OpenAPI](apps/api/openapi.json) dan tipe TypeScript hasil generasi |
| Autentikasi | JWT, cookie HttpOnly, pwdlib/Argon2 |
| Kontainer | Docker dan Docker Compose |

## System Prerequisites

Lingkungan Docker Compose memerlukan komponen berikut.

- Docker Engine atau Docker Desktop
- Docker Compose
- Port `3000` dan `5432` yang tersedia

Pengembangan lokal tanpa Docker memerlukan komponen berikut.

- Python `3.14` dan [uv](https://docs.astral.sh/uv/)
- Bun
- PostgreSQL lokal dengan dukungan pgvector

Untuk menjalankan percakapan dengan Gemini dan membuat embedding, siapkan `GOOGLE_API_KEY`. Pencarian teks lokal tetap tersedia untuk pedoman yang sudah diaktifkan. Alur percakapan dapat mengirim pesan pasien dan kutipan pedoman ke Gemini. Gunakan data sintetis untuk pengembangan dan demonstrasi.

## Environment Variables

Gunakan [`.env.example`](.env.example) sebagai acuan untuk mengisi `.env` di direktori utama proyek. Untuk akses lokal melalui HTTP, ubah `COOKIE_SECURE=true` menjadi `COOKIE_SECURE=false`.

| Variabel | Wajib | Keterangan |
| --- | --- | --- |
| `POSTGRES_USER` | Compose | Nama pengguna PostgreSQL. |
| `POSTGRES_PASSWORD` | Compose | Kata sandi PostgreSQL. |
| `POSTGRES_DB` | Compose | Nama basis data PostgreSQL. |
| `DATABASE_URL` | Opsional | API lokal mengutamakan URL ini. Jika kosong, API menggunakan tiga variabel PostgreSQL di atas dengan `POSTGRES_HOST` dan `POSTGRES_HOST_PORT` yang secara bawaan mengarah ke `localhost:5432`. Compose menyusun URL untuk layanan `db`. |
| `JWT_SECRET_KEY` | Ya | Kunci acak yang kuat untuk menandatangani token akses. |
| `COOKIE_SECURE` | Opsional | Nilai bawaan `true` untuk HTTPS. Gunakan `false` untuk HTTP lokal. |
| `GOOGLE_API_KEY` | Untuk Gemini | Kunci API untuk percakapan, penalaran klinis, dan embedding Google. |
| `API_URL` | Opsional | Alamat API bagi server SvelteKit. Nilai lokal `http://localhost:8000` diganti menjadi `http://api:8000` di Compose. |
| `CORS_ORIGINS` | Opsional | Daftar origin terpisah koma. Nilai bawaan `http://localhost:5173,http://localhost:3000`. |
| `CLINICAL_REASONING` | Opsional | Nilai `1` mengaktifkan Gemini untuk Asisten Keluhan dan perencanaan tinjauan klinis. |
| `CLINICAL_VECTOR_SEARCH` | Opsional | Nilai `1` memungkinkan pencarian vektor jika pencarian teks tidak menemukan hasil. Dokumen perlu memiliki embedding. |
| `ALGORITHM` | Opsional | Algoritma JWT dengan nilai bawaan `HS256`. |
| `EXPIRE_MINUTES` | Opsional | Masa berlaku token akses dalam menit dengan nilai bawaan `1200`. |

Berkas `.env.example` mengaktifkan kedua opsi `CLINICAL_*` dengan nilai `1`. Jika variabel tidak disetel, fitur terkait tidak aktif. Skrip impor pedoman mengatur pembuatan embedding secara terpisah melalui `--vectors` atau `--no-vectors`.

Jangan memasukkan `.env` ke repositori. Gunakan kunci dan kata sandi yang berbeda untuk setiap lingkungan.

## Getting Started

### Menjalankan dengan Docker Compose

1. Dari direktori utama proyek, salin konfigurasi jika `.env` belum ada, lalu isi nilainya sesuai tabel di atas.

   ```bash
   cp -n .env.example .env
   ```

2. Jalankan PostgreSQL dan bangun citra API.

   ```bash
   docker compose up -d db
   docker compose build api
   ```

3. Terapkan migrasi sebelum memulai API dan pekerja latar belakang.

   ```bash
   docker compose run --rm api alembic upgrade head
   ```

4. Untuk demonstrasi lokal, buat akun contoh jika diperlukan. Menjalankan ulang perintah ini akan mengatur ulang kata sandi dan fasilitas akun contoh. Lihat [Demo Credentials](#demo-credentials).

   ```bash
   docker compose run --rm api python scripts/seeder.py
   ```

5. Jalankan seluruh layanan, lalu buka <http://localhost:3000>.

   ```bash
   docker compose up --build
   ```

Compose menjalankan `db`, `api`, `clinical-worker`, dan `web`. Server SvelteKit meneruskan permintaan ke API melalui jaringan internal. Compose tidak membuka port `8000` di host. PostgreSQL dapat diakses melalui `127.0.0.1:5432`.

Gunakan `docker compose down` untuk menghentikan stack. Volume bernama `pgdata` menyimpan data PostgreSQL.

### Menjalankan backend secara lokal

Siapkan `.env` di direktori utama dan pastikan PostgreSQL sudah berjalan. Jika hanya menggunakan Docker untuk basis data, jalankan `docker compose up -d db` dari direktori utama.

```bash
cd apps/api
uv sync --frozen
uv run alembic upgrade head
uv run fastapi run app/main.py --host 0.0.0.0 --port 8000
```

Dokumentasi Swagger tersedia di <http://localhost:8000/docs>. Untuk memproses antrean tinjauan klinis, buka terminal lain dari direktori utama dan jalankan pekerja latar belakang.

```bash
cd apps/api
uv run python scripts/clinical_worker.py
```

**Menyiapkan pedoman RAG**

Migrasi menyiapkan tabel untuk pedoman. Impor setiap PDF yang ingin digunakan. Contoh berikut mengimpor PNPK dari direktori `apps/api`.

```bash
uv run python scripts/ingest_guidelines.py data/raw/pnpk_tb.pdf --title "PNPK Tata Laksana TB - Kemenkes RI"
```

Jika menggunakan Compose, jalankan perintah berikut dari direktori utama sebagai alternatif.

```bash
docker compose run --rm api python scripts/ingest_guidelines.py data/raw/pnpk_tb.pdf --title "PNPK Tata Laksana TB - Kemenkes RI"
```

Tanpa argumen berkas, skrip memproses entri yang tidak dikomentari dalam `FILES_TO_INGEST` di [skrip impor](apps/api/scripts/ingest_guidelines.py). Secara bawaan, skrip mengirim potongan teks ke Google untuk membuat embedding. Tambahkan `--no-vectors` untuk impor teks saja. Skrip melewati versi yang sudah tersimpan.

**Dokumen baru berstatus nonaktif.** Setelah memeriksa sumber, versi, dan hasil ekstraksi, pengelola basis data perlu mengaktifkan versi yang disetujui melalui kolom `guideline_documents.is_active` dan menonaktifkan versi yang digantikan. Periksa status dengan kueri berikut.

```sql
SELECT id, source_code, version, is_active
FROM guideline_documents
ORDER BY source_code, created_at DESC;
```

### Menjalankan frontend secara lokal

```bash
cd apps/web
bun install --frozen-lockfile
bun run dev
```

Frontend pengembangan akan tersedia di <http://localhost:5173>.

## Usage Example

**Contoh alur keluhan di aplikasi web**

Setiap kali masuk dengan akun pasien, pilih **Saya Pasien** atau **Saya Pendamping** di `/auth/konfirmasi-pengguna`. Pilihan berlaku selama sesi tersebut. Untuk berganti pengguna, keluar lalu masuk kembali. Mode pendamping menampilkan label **Pendamping** dan mencatat siapa yang mengisi skrining, melaporkan keluhan, atau mengonfirmasi obat berdasarkan pilihan saat masuk.

Pasien atau pendamping membuka **Asisten Keluhan** dan menjawab pertanyaan klarifikasi. Setelah laporan terkirim, Programer TB di fasilitas pasien membuka **Keluhan** untuk meninjau ringkasan, pesan asli, dan rujukan yang tersedia. Saat Programer TB menyetujui waktu kunjungan, sistem membuat janji dan mengirim notifikasi dalam aplikasi ke akun pasien yang terhubung.

Tombol **Keluhan baru** membuka percakapan kosong. Setelah asisten bertanya “Ada keluhan lain?”, pasien juga dapat menjawab “Tidak” atau “Sudah” untuk menutup percakapan. Laporan yang sudah dikirim tetap tersedia bagi Programer TB.

**Contoh API lokal**

Contoh ini menggunakan API yang dijalankan langsung pada port `8000` dan akun Laboran dari skrip seeder. Masuk dan simpan cookie sesi ke berkas sementara.

```bash
cookie_file=$(mktemp)
curl -c "$cookie_file" \
  -H "Content-Type: application/json" \
  -d '{"username":"laboran","password":"laboran#123"}' \
  http://localhost:8000/api/v1/auth/login
```

Periksa identitas pengguna yang sedang masuk, lalu hapus berkas cookie.

```bash
curl -b "$cookie_file" \
  http://localhost:8000/api/v1/auth/me
rm -f "$cookie_file"
```

Beberapa endpoint lain tersedia sesuai hak akses masing-masing peran.

```text
GET  /api/v1/specimens
POST /api/v1/specimens/registration
GET  /api/v1/specimens/{specimen_id}
GET  /api/v1/specimens/{specimen_id}/qrcode
POST /api/v1/reports/drafts
POST /api/v1/reports/{report_id}/submit
POST /api/v1/reports/{report_id}/approval
POST /api/v1/agent/chat
POST /api/v1/complaints/{complaint_id}/decision
POST /api/v1/agent/resume
```

Lihat [spesifikasi OpenAPI](apps/api/openapi.json) untuk parameter, skema respons, dan daftar endpoint `/api/v1`.

## Demo Credentials

Akun berikut dibuat oleh [skrip seeder](apps/api/scripts/seeder.py) untuk demonstrasi lokal.

| Peran | Username | Password |
| --- | --- | --- |
| Programer TB | `programer` | `programer#123` |
| Laboran | `laboran` | `laboran#123` |
| Pasien | `pasien` | `pasien#123` |

**Fasilitas demo** — Akun Programer TB, Laboran, Pasien, dan rekam pasien contoh berada di Puskesmas Harapan. Puskesmas Mentari tersedia sebagai tujuan pengiriman spesimen.

Akun demo hanya untuk lingkungan pengembangan atau demonstrasi. Jangan gunakan kredensial ini pada deployment produksi.

## License & Acknowledgements

Proyek ini dilisensikan di bawah **Apache License 2.0**. Detail lisensi tersedia pada [LICENSE](LICENSE).

SIGAP-TB dibangun dengan dukungan ekosistem open source, termasuk SvelteKit, FastAPI, SQLAlchemy, Alembic, PostgreSQL, pgvector, LangGraph, LangChain, Docker, dan Bun.
