# FindIt – Smart Lost & Found

> One platform to find what's lost and return what's found.

FindIt adalah aplikasi web untuk melaporkan, mencari, dan menemukan kembali barang hilang di lingkungan Universitas Indonesia. Fitur utamanya adalah **Smart Matching**, yaitu pencocokan otomatis antara laporan barang hilang dan barang ditemukan berdasarkan nama, deskripsi, kategori, warna, lokasi, dan tanggal.

> Similarity score hanya menunjukkan kemiripan informasi, bukan jaminan kepemilikan. Kepemilikan tetap harus diverifikasi.

## Status Pengembangan

| Fitur | Status |
|---|---|
| Setup project (Flask, database, struktur folder) | Selesai |
| Register & Login | Belum |
| Report Lost & Found Items | Belum |
| Browse Items, Search & Filter | Belum |
| Smart Matching | Belum |
| My Reports & status laporan | Belum |
| Profile | Belum |
| Claim & Verification (tambahan) | Belum |

## Tech Stack

| Bagian | Teknologi |
|---|---|
| Frontend | HTML, CSS, JavaScript, Bootstrap 5 |
| Backend | Python Flask, Jinja2 |
| Database | SQLite + Flask-SQLAlchemy |
| Auth | Flask-Login |
| Matching | RapidFuzz |

## Struktur Project

```
Projek-DDP1/
├── app/
│   ├── __init__.py          # create_app, db, login manager
│   ├── models.py            # model database (User, Item)
│   ├── routes/              # blueprint tiap fitur
│   ├── services/matching.py # algoritma Smart Matching
│   ├── templates/           # halaman HTML (Jinja2)
│   └── static/              # css, js, uploads
├── config.py                # konfigurasi aplikasi
├── run.py                   # entry point
├── requirements.txt         # daftar dependensi
└── .env.example             # contoh environment variable
```

## Cara Menjalankan (Lokal)

Prasyarat: Python 3.10+ dan Git. Di Windows, gunakan Git Bash.

```bash
# 1. Clone repository
git clone https://github.com/USERNAME/Projek-DDP1.git
cd Projek-DDP1

# 2. Buat dan aktifkan virtual environment
python -m venv venv
source venv/Scripts/activate      # Windows (Git Bash)
# source venv/bin/activate        # Mac / Linux

# 3. Instal dependensi
python -m pip install -r requirements.txt

# 4. Salin file environment
cp .env.example .env

# 5. Jalankan aplikasi
python run.py
```

Buka http://127.0.0.1:5000 di browser.

## Troubleshooting (Windows)

Jika muncul error `DLL load failed ... Application Control policy has blocked this file`, Windows memblokir file binary milik library. Hapus file binary tersebut agar library memakai versi Python murni:

```bash
find venv/Lib/site-packages/sqlalchemy -name "*.pyd" -delete
find venv/Lib/site-packages/markupsafe -name "*.pyd" -delete
export RAPIDFUZZ_IMPLEMENTATION=python
```

## Alur Kerja Tim

- Jangan push langsung ke `main`. Buat branch per fitur: `feature/nama-fitur`.
- Selalu `git pull` dari `main` sebelum mulai bekerja.
- Gabungkan lewat Pull Request dan minta review satu anggota tim.
- Library baru: `python -m pip install <nama>` lalu `python -m pip freeze > requirements.txt`.
- Format pesan commit: `feat: ...`, `fix: ...`, `docs: ...`, `refactor: ...`.

## Tim

- Rameyza Alya Mahirah Wahid
- Rafif Ahmad
- Raissa Tasanee P

Mata Kuliah: Dasar-Dasar Pemrograman 1 (DDP1), Universitas Indonesia.
