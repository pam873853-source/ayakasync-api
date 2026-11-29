# AYAKA SYNC API

**One API. Multiple Possibilities.**

AYAKA SYNC API adalah platform REST API full-stack:

- Backend: Python FastAPI
- Database: Neon PostgreSQL with SQLAlchemy 2 + psycopg/PostgreSQL driver
- Migrations: Alembic + `database/schema.sql`
- Frontend: HTML5, CSS3, JavaScript (Lucide Icons, Chart.js)
- Hosting target: Vercel Python runtime + static frontend
- Nama Admin: Ayaka Sync
- Nama Owner: OLPI STORE
- Nama Creator: ayakaapi
- Branding: `Powered by ayakaapi`
- WhatsApp: https://whatsapp.com/channel/0029VbEbK4dHgZWWJmXFP52o
- GitHub: https://github.com/pam873853-source

Final branding:

```text
AYAKA SYNC API
Created by ayakaapi
Owner: OLPI STORE
WhatsApp: https://whatsapp.com/channel/0029VbEbK4dHgZWWJmXFP52o
GitHub: https://github.com/pam873853-source
```

## 1. Pengenalan AYAKA SYNC API

AYAKA SYNC API menyediakan dokumentasi API dinamis, API Key, paket, pembayaran QR dengan verifikasi admin, redeem code, statistik database, downloader berizin, AI provider, dan Admin Panel. Semua response JSON konsisten dengan `status`, `creator`, `message`, `data`, `meta`, `contact`, `powered_by`, `branding`, dan `app_name`. Tidak ada endpoint dummy, data statistik palsu, atau respons sukses palsu. Fitur eksternal menghasilkan error jelas jika provider belum dikonfigurasi.

## 2. Teknologi yang digunakan

- FastAPI
- Uvicorn
- SQLAlchemy 2
- Neon PostgreSQL
- Alembic
- bcrypt password hashing
- Secure HttpOnly session cookies + CSRF token
- SHA-256 hashed API keys with cryptographically secure random generator
- `X-API-Key`
- Rate limiting
- S3-compatible object storage
- Chart.js
- Lucide Icons

## 3. Struktur folder

```text
ayaka-sync-api/
├── api/index.py
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── dependencies.py
│   ├── models/
│   ├── schemas/
│   ├── routes/
│   ├── services/
│   ├── downloader/
│   ├── middleware/
│   └── utils/
├── frontend/
│   ├── index.html
│   ├── pages/
│   ├── css/
│   ├── js/
│   └── public/assets/
├── database/schema.sql
├── migrations/
├── tests/
├── scripts/
├── requirements.txt
├── vercel.json
├── alembic.ini
├── .env.example
├── .gitignore
└── README.md
```

`frontend/public/assets/ayaka-qr.png` harus diisi dengan QR Code asli pemilik. Jangan membuat QR baru atau mengganti QR asli. `/api/payments/qr-code` mengembalikan asset tersebut dan error `QR_CODE_NOT_FOUND` jika belum ada.

## 4. Instalasi dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## 5. Konfigurasi `.env`

Jangan commit `.env`. `.env.example` hanya template. `DATABASE_URL`, `SECRET_KEY`, `SESSION_SECRET`, `INITIAL_ADMIN_PASSWORD`, provider key, object storage key, dan SMTP secret harus diisi di environment, bukan hardcoded.

```env
APP_NAME=AYAKA SYNC API
ADMIN_DISPLAY_NAME=Ayaka Sync
OWNER_NAME=OLPI STORE
CREATOR_NAME=ayakaapi
BRANDING=Powered by ayakaapi
BASE_URL=https://YOUR-VERCEL-DOMAIN.vercel.app

DATABASE_URL=postgresql://user:password@host.neon.tech/dbname?sslmode=require
SECRET_KEY=...
SESSION_SECRET=...
SESSION_COOKIE_NAME=ayaka_session
SESSION_TTL_HOURS=168
SESSION_COOKIE_SECURE=true
SESSION_COOKIE_SAMESITE=lax

INITIAL_ADMIN_USERNAME=OLPI STORE
INITIAL_ADMIN_PASSWORD=
INITIAL_ADMIN_EMAIL=admin@example.com

AI_API_KEY=
AI_API_BASE_URL=
AI_DEFAULT_MODEL=

OBJECT_STORAGE_ENDPOINT=
OBJECT_STORAGE_ACCESS_KEY=
OBJECT_STORAGE_SECRET_KEY=
OBJECT_STORAGE_BUCKET=
OBJECT_STORAGE_REGION=auto
OBJECT_STORAGE_PUBLIC_BASE_URL=

SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
EMAIL_FROM=

SPOTIFY_CLIENT_ID=
SPOTIFY_CLIENT_SECRET=

DOWNLOAD_PROVIDER_BASE_URL=
DOWNLOAD_PROVIDER_API_KEY=
DOWNLOAD_MAX_FILE_BYTES=104857600
DOWNLOAD_TIMEOUT_SECONDS=60

WHATSAPP_CHANNEL=https://whatsapp.com/channel/0029VbEbK4dHgZWWJmXFP52o
GITHUB_URL=https://github.com/pam873853-source
QR_CODE_PATH=frontend/public/assets/ayaka-qr.png
```

Environment lain: `CORS_ORIGINS`, `RATE_LIMIT_PER_MINUTE`, `MAX_UPLOAD_BYTES`, `SPOTIFY_REDIRECT_URI`, `DATABASE_POOL_SIZE`, `DATABASE_MAX_OVERFLOW`, `DATABASE_POOL_TIMEOUT`, `SESSION_COOKIE_SECURE`.

## 6. Membuat database Neon

1. Buat project Neon PostgreSQL.
2. Copy connection string ke `DATABASE_URL`.
3. Gunakan `sslmode=require`.
4. Jalankan schema/migration.

## 7. Menjalankan migration

```bash
alembic upgrade head
```

atau langsung schema SQL:

```bash
python scripts/bootstrap_database.py
```

Schema lengkap ada di `database/schema.sql`. Tabel wajib:

1. users
2. api_keys
3. plans
4. subscriptions
5. api_endpoints
6. api_requests
7. request_logs
8. payments
9. payment_proofs
10. redeem_codes
11. redeem_history
12. admin_logs
13. system_settings
14. downloader_jobs

Tabel pendukung: `sessions`, `password_reset_tokens`, `short_urls`. Semua tabel memiliki primary key, created_at, updated_at, indexes, dan foreign keys jika diperlukan. Trigger `set_updated_at` memperbarui `updated_at`. `plans` seed FREE Rp0, PRO Rp10.000, INTERPRICE / ENTERPRISE Rp15.000 dengan limit `NULL` sampai admin mengatur. 20 endpoint inti seed otomatis.

## 8. Menjalankan project secara lokal

```bash
uvicorn backend.main:app --reload
```

atau:

```bash
uvicorn api.index:app --reload
```

Frontend disajikan dari `frontend/`. Buka `http://127.0.0.1:8000`. Jika `DATABASE_URL` belum diisi, endpoint database menghasilkan error jujur dan sistem tidak mengklaim terhubung.

## 9. Membuat akun admin pertama

Admin credential tidak ditulis di source code. Atur environment lalu jalankan:

```bash
INITIAL_ADMIN_USERNAME="OLPI STORE"
INITIAL_ADMIN_PASSWORD="..."
INITIAL_ADMIN_EMAIL="admin@example.com"
python scripts/bootstrap_admin.py
```

Jika `INITIAL_ADMIN_PASSWORD` kosong, admin tidak dibuat. Untuk meminta password awal `AYAKA12`, isi `INITIAL_ADMIN_PASSWORD=AYAKA12` di `.env` atau secret Vercel, bukan di source. Password di-hash bcrypt. `must_change_password=true`, dan pengguna harus mengganti password saat login pertama. Role: `user`, `admin`, `owner`. Admin Panel membutuhkan role `admin`/`owner` dan CSRF. `/api/admin/*` divalidasi backend.

## 10. Deploy ke Vercel

1. Push repo ke GitHub.
2. Import project di Vercel.
3. Set output `frontend`, Python entry `api/index.py`.
4. Set `BASE_URL=https://YOUR-VERCEL-DOMAIN.vercel.app`.
5. Set `DATABASE_URL` Neon, `SECRET_KEY`, `SESSION_SECRET`, `INITIAL_ADMIN_*`.
6. Set `CORS_ORIGINS=https://YOUR-VERCEL-DOMAIN.vercel.app`.
7. Set `SESSION_COOKIE_SECURE=true`.
8. Jalankan `alembic upgrade head` atau `python scripts/bootstrap_database.py`.
9. Upload `ayaka-qr.png` ke `frontend/public/assets/`.
10. Redeploy dan test.

`vercel.json` merouting `/api/*` ke `/api/index.py`, `/s/*` ke backend, dan halaman frontend ke `frontend`. Vercel filesystem sementara tidak dipakai untuk file permanen. Bukti pembayaran wajib object storage permanen. Data permanen wajib Neon. Proses downloader berat tidak dijalankan blocking tanpa mempertimbangkan timeout serverless; provider eksternal menerima job dan `downloader_jobs` menyimpan status. WebSocket tidak dipakai; statistik memakai polling. Deployment tidak diklaim berhasil sebelum diuji.

## 11. Mengatur domain Base URL

Set `BASE_URL` ke domain Vercel sendiri. Contoh:

```text
https://YOUR-VERCEL-DOMAIN.vercel.app
```

Docs menghasilkan URL endpoint dari `window.location.origin` di frontend dan `BASE_URL` untuk link eksternal. Placeholder contoh tidak memakai API key asli.

## 12. Membuat API Key

Login → Profil → API Key Management → Generate API Key. API Key format `ayaka_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx`. Secret hanya ditampilkan sekali. Database hanya menyimpan SHA-256 hash, prefix, last4. Fitur Copy, Rename, Revoke, Delete, Regenerate, created time, usage, last request. Revoked key tidak bisa digunakan. Limit mengikuti paket aktif dan `max_requests`.

Request:

```http
X-API-Key: YOUR_API_KEY
```

Endpoint publik yang memang ditetapkan tidak membutuhkan key; endpoint lain membutuhkan `X-API-Key`. Semua penggunaan dicatat di `api_keys`, `api_requests`, `request_logs`, `admin_logs` jika admin.

## 13. Menggunakan endpoint

Semua endpoint memiliki method, URL, parameter, validation, authentication, response, error handling, dokumentasi, contoh. Docs total endpoint dihitung dari `api_endpoints` aktif, bukan hardcoded. Kategori, filter, search, accordion, Try It, Copy CURL, Copy JavaScript, Copy Python, JSON viewer, syntax highlighting aktif.

### 20 endpoint inti

1. `GET /api/ai/models`
2. `POST /api/ai/chat`
3. `POST /api/ai/translate`
4. `POST /api/ai/summarize`
5. `POST /api/downloader/tiktok/mp3`
6. `POST /api/downloader/tiktok/mp4`
7. `POST /api/downloader/youtube/mp3`
8. `POST /api/downloader/youtube/mp4`
9. `POST /api/downloader/instagram`
10. `GET /api/downloader/spotify`
11. `GET /api/downloader/spotify/preview`
12. `GET /api/tools/ping`
13. `GET /api/tools/info`
14. `POST /api/tools/shortener`
15. `GET /api/tools/qr`
16. `POST /api/tools/base64`
17. `GET /api/account/profile`
18. `GET /api/account/usage`
19. `GET /api/account/history`
20. `GET /api/system/status`

## 14. Contoh CURL

```bash
curl -X POST "https://YOUR-VERCEL-DOMAIN.vercel.app/api/downloader/tiktok/mp3" \
  -H "X-API-Key: YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url": "YOUR_AUTHORIZED_MEDIA_URL"}'
```

## 15. Contoh Node.js

```javascript
const response = await fetch("https://YOUR-VERCEL-DOMAIN.vercel.app/api/downloader/tiktok/mp3", {
  method: "POST",
  headers: { "X-API-Key": process.env.AYAKA_API_KEY, "Content-Type": "application/json" },
  body: JSON.stringify({ url: "YOUR_AUTHORIZED_MEDIA_URL" })
});
console.log(await response.json());
```

## 16. Contoh Python

```python
import requests

response = requests.post(
    "https://YOUR-VERCEL-DOMAIN.vercel.app/api/downloader/tiktok/mp3",
    headers={"X-API-Key": "YOUR_API_KEY", "Content-Type": "application/json"},
    json={"url": "YOUR_AUTHORIZED_MEDIA_URL"},
    timeout=60,
)
print(response.json())
```

## 17. Mengatur provider downloader

Six downloader categories: TikTok MP3, TikTok MP4, YouTube MP3, YouTube MP4, Instagram, Spotify Metadata & Preview. Backend memvalidasi hostname, hanya http/https, blokir localhost/private IP, SSRF, userinfo, domain sesuai layanan, size, timeout, file type, dan limit. Tidak membypass login, konten privat, paywall, DRM, atau pembatasan teknis. Tidak memproses konten yang tidak boleh diunduh.

Provider downloader berizin via `DOWNLOAD_PROVIDER_BASE_URL` dan `DOWNLOAD_PROVIDER_API_KEY`. `DOWNLOAD_PROVIDER`, `TIKTOK_API_KEY`, `RAPIDAPI_KEY`, dan `RAPIDAPI_HOST` dapat dipakai sesuai provider. Backend `POST {DOWNLOAD_PROVIDER_BASE_URL}/jobs`. Jika provider berbayar tidak dikonfigurasi, backend memakai fallback gratis `yt-dlp` untuk sumber publik/berhak unduh; `DOWNLOAD_PROVIDER=yt-dlp`. Jika provider gagal, status `FAILED`, user melihat `Layanan download sedang dalam perawatan, coba lagi`, error asli + missing env dicatat server. `/api/admin/providers` menampilkan provider aktif/tidak aktif. `downloader_jobs` menyimpan status.

Spotify memakai API resmi `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`; metadata + `preview_url` apabila tersedia resmi. `GET /api/downloader/spotify/preview`. Jika belum dikonfigurasi, `SPOTIFY_NOT_CONFIGURED`.

AI provider memakai `AI_API_KEY`, `AI_API_BASE_URL`, `AI_DEFAULT_MODEL`, OpenAI-compatible `/models`, `/chat/completions`. Jika provider belum dikonfigurasi, `AI_PROVIDER_NOT_CONFIGURED`, tidak mengklaim AI aktif.

## 18. Mengatur QR pembayaran

Simpan QR asli pemilik di `frontend/public/assets/ayaka-qr.png`. Jangan membuat QR baru. `GET /api/payments/qr-code`. `GET /api/tools/qr` terpisah untuk QR generator.

Alur: pilih paket → hitung harga backend → apply redeem backend → total → QR → bayar → upload screenshot bukti → validasi format/ukuran → object storage permanen → status `PENDING` / `WAITING_VERIFICATION` → tombol `Saya Sudah Bayar` aktif setelah upload → admin notifikasi → admin cek bukti → approve/reject + alasan → paket aktif otomatis. Tidak mengaktifkan paket hanya klik user. Status `PENDING`, `WAITING_VERIFICATION`, `APPROVED`, `REJECTED`, `EXPIRED`. Upload validasi backend, bukan hanya JS. Bukti `image/png`, `image/jpeg`, `image/webp`, `application/pdf`, max `MAX_UPLOAD_BYTES`, `payment_proofs`, object storage.

## 19. Mengatur object storage

S3-compatible: `OBJECT_STORAGE_ENDPOINT`, `OBJECT_STORAGE_ACCESS_KEY`, `OBJECT_STORAGE_SECRET_KEY`, `OBJECT_STORAGE_BUCKET`, `OBJECT_STORAGE_REGION`, `OBJECT_STORAGE_PUBLIC_BASE_URL`. Jika belum dikonfigurasi, upload error `OBJECT_STORAGE_NOT_CONFIGURED`. Tidak simpan bukti permanen di localStorage/filesystem Vercel.

## 20. Mengelola redeem code

Kode `AYK-482913`, prefix AYK + 6 angka, unique server-side. Diskon `PERCENTAGE` atau `FIXED`, paket berlaku, max uses, expiry, active, per user limit, history. `POST /api/redeem/validate`. Diskon dihitung backend dari `redeem_codes`, tidak boleh memanipulasi harga browser, tidak negatif, tidak melebihi limit, prevent repeated use, record user, `redeem_history`, payment total berubah. Admin: `/api/admin/redeem`, `/api/admin/redeem/generate`, `/api/admin/redeem-history`.

## 21. Admin Panel

`/admin`. Admin display name Ayaka Sync, owner OLPI STORE. Login awal username `OLPI STORE`; password via env, must change. RBAC. Dashboard, users, suspend/delete confirm, API key view, profile, plan, endpoint CRUD, plans, payments proof approve/reject, redeem, system settings, admin logs. `app_name`, `base_url`, `whatsapp_channel`, `github_url`, `creator_name`, price, request limits, status, maintenance. Every admin action `admin_logs`.

## 22. Chat AI

Floating Chat AI. Welcome, input, send, loading, history. Membantu endpoint, CURL, JS, Python, error. Provider env. Jangan mengklaim AI aktif jika provider belum dikonfigurasi.

## 23. Keamanan

Password bcrypt; API key SHA-256 + secure random; rate limiting; validation; SQL injection protection SQLAlchemy; XSS escaping; CSRF `X-CSRF-Token`; CORS; HttpOnly Secure SameSite; upload validation/size; URL validation; admin authorization; audit logs; no secrets in response; no stack trace; no private data leaks. Downloader SSRF protection. `SECRET_KEY`, `SESSION_SECRET`, DB URL, provider keys, user API keys never returned. `SESSION_COOKIE_SECURE=true`.

## 24. Testing

```bash
pytest
```

Tests mencakup auth, API keys, endpoints, payments, redeem, security. Automated pytest + integration testing terhadap database staging saat `DATABASE_URL` test tersedia. Checklist fitur hanya diklaim setelah test nyata. Fitur eksternal tidak diklaim aktif tanpa provider. `/api/system/status` menampilkan provider configured honestly. Tidak ada tombol dummy, error JS, endpoint data palsu, atau success palsu.

## 25. Deployment checklist

- [ ] Website dapat dibuka
- [ ] Register/login/logout/session
- [ ] Neon terhubung
- [ ] API Key create/validate/revoke/regenerate
- [ ] 20 endpoint terdaftar
- [ ] Try It/CURL/JS/Python
- [ ] Downloader URL validation + provider
- [ ] Statistik DB
- [ ] Pland/price/limits admin
- [ ] Redeem server-side
- [ ] QR asset
- [ ] Proof upload + object storage
- [ ] Tombol pembayaran locked sebelum upload
- [ ] Admin proof approve + subscription
- [ ] Admin users/endpoints/plans/payments/redeem/settings
- [ ] Dark mode + mobile + bottom nav
- [ ] No dummy/no false success
