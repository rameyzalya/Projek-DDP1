"""Helper form laporan barang: baca form, validasi, dan pengelolaan foto.

Dipakai bersama oleh route report (buat) dan edit.
"""
import os
import re
import uuid
from datetime import datetime, date

from flask import current_app

CATEGORIES = ["Elektronik", "Dompet & Kartu", "Kunci", "Tas", "Pakaian",
              "Dokumen", "Aksesori", "Lainnya"]
ALLOWED_EXT = {"jpg", "jpeg", "png", "webp"}
CONTACT_TYPES = ("whatsapp", "instagram")
STATUS_LABELS = {"active": "Masih dicari",
                 "claim_pending": "Klaim diproses",
                 "resolved": "Sudah kembali"}
FORM_FIELDS = ("report_type", "name", "category", "description", "color",
               "location", "date", "contact_type", "contact")


def read_form(source):
    """Ambil semua field form (sudah di-strip) menjadi dict."""
    return {k: source.get(k, "").strip() for k in FORM_FIELDS}


def has_file(f):
    return f is not None and f.filename != ""


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT

def is_real_image(file):
    """Cek isi file (bukan hanya ekstensi): JPEG, PNG, atau WEBP asli."""
    head = file.stream.read(12)
    file.stream.seek(0)
    return (head.startswith(b"\xff\xd8\xff")                          # JPEG
            or head.startswith(b"\x89PNG\r\n\x1a\n")                    # PNG
            or (head[:4] == b"RIFF" and head[8:12] == b"WEBP"))        # WEBP

def save_photo(file):
    """Simpan foto dengan nama acak (uuid), kembalikan nama file."""
    ext = file.filename.rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    file.save(os.path.join(folder, filename))
    return filename


def delete_photo(filename):
    """Hapus file foto dari disk. Aman dipanggil dengan None / file hilang."""
    if not filename:
        return
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    try:
        os.remove(path)
    except FileNotFoundError:
        pass


def clean_contact(contact_type, raw):
    """Validasi kontak. Return (nilai_bersih, pesan_error)."""
    raw = raw.strip()
    if not raw:
        return "", "Kontak wajib diisi."
    if contact_type == "whatsapp":
        digits = re.sub(r"[\s\-().]", "", raw)
        if digits.startswith("+62"):
            digits = "0" + digits[3:]
        elif digits.startswith("62"):
            digits = "0" + digits[2:]
        if not re.fullmatch(r"08\d{8,12}", digits):
            return "", "Nomor WhatsApp tidak valid (contoh: 081234567890)."
        return digits, None
    username = raw.lstrip("@")
    if not re.fullmatch(r"[A-Za-z0-9._]{1,30}", username):
        return "", "Username Instagram tidak valid (huruf, angka, titik, garis bawah)."
    return username, None


def validate(form, photo):
    """Validasi field laporan (di luar jenis laporan dan status).

    Returns:
        (data, errors). `data` berisi nilai bersih siap disimpan ke Item
        (belum termasuk foto). Hanya dipakai bila `errors` kosong.
    """
    errors = []

    if not form["name"]:
        errors.append("Nama barang wajib diisi.")
    elif len(form["name"]) > 150:
        errors.append("Nama barang maksimal 150 karakter.")
    if form["category"] not in CATEGORIES:
        errors.append("Pilih kategori yang valid.")
    if not form["description"]:
        errors.append("Deskripsi wajib diisi.")
    if not form["location"]:
        errors.append("Lokasi wajib diisi.")
    elif len(form["location"]) > 150:
        errors.append("Lokasi maksimal 150 karakter.")
    if len(form["color"]) > 50:
        errors.append("Warna maksimal 50 karakter.")

    parsed_date = None
    try:
        parsed_date = datetime.strptime(form["date"], "%Y-%m-%d").date()
        if parsed_date > date.today():
            errors.append("Tanggal tidak boleh di masa depan.")
    except ValueError:
        errors.append("Format tanggal tidak valid.")

    contact_value = ""
    if form["contact_type"] not in CONTACT_TYPES:
        errors.append("Pilih jenis kontak (WhatsApp atau Instagram).")
    else:
        contact_value, err = clean_contact(form["contact_type"], form["contact"])
        if err:
            errors.append(err)

    if has_file(photo) and not (allowed_file(photo.filename) and is_real_image(photo)):
        errors.append("Foto harus berformat JPG, PNG, atau WEBP yang valid.")
        
    data = {
        "name": form["name"],
        "category": form["category"],
        "description": form["description"],
        "color": form["color"].lower() or None,
        "location": form["location"],
        "date": parsed_date,
        "contact_type": form["contact_type"],
        "contact": contact_value,
    }
    return data, errors