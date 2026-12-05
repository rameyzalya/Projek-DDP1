# FindIt – Smart Lost & Found

> One platform to find what's lost and return what's found.

FindIt adalah aplikasi web untuk melaporkan, mencari, dan menemukan kembali barang hilang di lingkungan Universitas Indonesia. Pengguna bisa melaporkan barang yang hilang atau ditemukan, menelusuri laporan orang lain, lalu mengajukan klaim yang diverifikasi oleh pemilik laporan.

Fitur utamanya adalah **Smart Matching**, yaitu pencocokan otomatis antara laporan barang hilang dan barang ditemukan berdasarkan nama, deskripsi, kategori, warna, lokasi, dan tanggal.

> Similarity score hanya menunjukkan kemiripan informasi, bukan jaminan kepemilikan. Kepemilikan tetap harus diverifikasi lewat proses klaim.

## Fitur

### Akun
- Register dan login dengan Flask-Login.
- Indikator kekuatan password saat mendaftar, serta tombol tampilkan/sembunyikan password.
- Logout lewat request `POST`.

### Laporan Barang
- Buat laporan **Barang Hilang** atau **Barang Ditemukan** lengkap dengan nama, kategori, deskripsi, warna, lokasi, tanggal, dan foto.
- Edit laporan milik sendiri.
- Hapus laporan. Foto ikut dihapus dari server setelah data berhasil dihapus dari database.
- Laporan tidak bisa dihapus selama ada klaim aktif.

### Dashboard
- Daftar barang hilang dan barang ditemukan dalam bentuk kartu.
- Pencarian kata kunci, filter, dan pil kategori.
- Chip filter aktif dengan tombol reset.
- Pagination.
- Ringkasan statistik (hilang, ditemukan, laporan saya, sudah kembali).

### Smart Matching
- Rekomendasi kecocokan antara laporan barang hilang dan barang ditemukan.
- Setiap rekomendasi menampilkan persentase kemiripan dan bar skor.
- Dihitung dengan RapidFuzz di `app/services/matching.py`.

### Claim & Verification
- Pengguna lain dapat mengajukan klaim ke barang yang ditemukan.
- Pemilik laporan (penemu) menyetujui atau menolak klaim yang masuk.
- Semua perubahan status lewat `app/services/claim_flow.py` supaya status laporan selalu sinkron dengan data klaim.

### My Reports
- Daftar semua laporan milik sendiri, lengkap dengan badge jenis, status, dan penanda klaim menunggu.
- Ringkasan jumlah laporan per status.
- Tab filter berdasarkan jenis laporan (hilang / ditemukan).
- Aksi cepat: lihat, edit, tandai selesai, buka kembali, dan hapus.

### Profile
- Kartu identitas pengguna.
- Peringatan jumlah klaim masuk yang menunggu keputusan.
- Statistik laporan dan tingkat penyelesaian.
- Jumlah klaim yang pernah diajukan dan yang disetujui.
- Lima laporan terbaru.

## Alur Status Laporan

| Status | Label di aplikasi | Keterangan |
|---|---|---|
| `active` | Masih dicari | Laporan baru dibuat dan belum ada klaim aktif |
| `claim_pending` | Klaim diproses | Ada klaim yang menunggu keputusan pemilik laporan |
| `resolved` | Sudah kembali | Laporan selesai |

Aturan perubahan status:

- `claim_pending` hanya muncul otomatis saat ada pengajuan klaim, tidak bisa diatur manual.
- Pemilik laporan dapat mengubah status dari belum selesai menjadi `resolved`.
- Laporan `resolved` dapat dibuka kembali menjadi `active`, kecuali ada klaim yang sudah disetujui.
- Laporan dengan status `claim_pending` tidak dapat dihapus.
- Menghapus laporan ikut menghapus klaim terkait (cascade).

## Tech Stack

| Bagian | Teknologi |
|---|---|
| Frontend | HTML, CSS, JavaScript, Bootstrap 5, Bootstrap Icons |
| Font | Plus Jakarta Sans |
| Backend | Python Flask, Jinja2 |
| Database | SQLite + Flask-SQLAlchemy |
| Auth | Flask-Login |
| Matching | RapidFuzz |

## Struktur Project

```
Projek-DDP1/
├── app/
│   ├── __init__.py            # create_app, db, login manager
│   ├── models.py              # model database (User, Item, Claim)
│   ├── routes/
│   │   ├── auth.py            # register, login, logout
│   │   ├── items.py           # buat, detail, edit laporan, dashboard
│   │   └── reports.py         # My Reports dan Profile
│   ├── services/
│   │   ├── matching.py        # algoritma Smart Matching
│   │   ├── claim_flow.py      # alur klaim dan perubahan status
│   │   └── item_form.py       # validasi form, label status, hapus foto
│   ├── templates/
│   │   ├── base.html          # layout dasar (navbar, flash, footer)
│   │   ├── index.html         # landing page
│   │   └── reports/           # my_reports.html, profile.html
│   └── static/
│       ├── css/style.css      # seluruh gaya aplikasi
│       ├── js/main.js         # interaksi sisi klien
│       └── uploads/           # foto laporan
├── config.py                  # konfigurasi aplikasi
├── run.py                     # entry point
├── requirements.txt           # daftar dependensi
└── .env.example               # contoh environment variable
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

## Troubleshooting

### Windows memblokir library (DLL load failed)

Jika muncul error `DLL load failed ... Application Control policy has blocked this file`, Windows memblokir file binary milik library. Hapus file binary tersebut agar library memakai versi Python murni:

```bash
find venv/Lib/site-packages/sqlalchemy -name "*.pyd" -delete
find venv/Lib/site-packages/markupsafe -name "*.pyd" -delete
export RAPIDFUZZ_IMPLEMENTATION=python
```

### Tampilan tidak berubah setelah edit CSS

Browser menyimpan `style.css` di cache. Tekan `Ctrl + F5` untuk memuat ulang tanpa cache.

### Error `BuildError` pada template

Nama endpoint di `url_for(...)` tidak cocok dengan nama fungsi di blueprint. Daftar endpoint yang tersedia bisa dilihat dengan:

```bash
flask routes
```

## Alur Kerja Tim

- Jangan push langsung ke `main`. Buat branch per fitur: `feature/nama-fitur`.
- Selalu `git pull` dari `main` sebelum mulai bekerja.
- Gabungkan lewat Pull Request dan minta review satu anggota tim.
- Library baru: `python -m pip install <nama>` lalu `python -m pip freeze > requirements.txt`.
- Format pesan commit: `feat: ...`, `fix: ...`, `docs: ...`, `refactor: ...`.
- Gaya CSS: tiap halaman punya prefix sendiri (`fi-` dashboard, `fi-pf-` profile, `fi-mr-` My Reports) agar tidak bentrok. Warna dan ukuran dasar diambil dari variabel di bagian *Design tokens* pada `style.css`.

## Tim

- Rameyza Alya Mahirah Wahid
- Rafif Ahmad
- Raissa Tasanee P

Mata Kuliah: Dasar-Dasar Pemrograman 1 (DDP1), Universitas Indonesia.