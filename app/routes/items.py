import os
import re
import uuid
from datetime import datetime, date

from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, current_app)
from flask_login import login_required, current_user

from app import db
from app.models import Item

items_bp = Blueprint("items", __name__)

CATEGORIES = ["Elektronik", "Dompet & Kartu", "Kunci", "Tas", "Pakaian",
              "Dokumen", "Aksesori", "Lainnya"]
ALLOWED_EXT = {"jpg", "jpeg", "png", "webp"}
CONTACT_TYPES = ("whatsapp", "instagram")


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT


def save_photo(file):
    """Simpan foto dengan nama acak (uuid), kembalikan nama file."""
    ext = file.filename.rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    file.save(os.path.join(folder, filename))
    return filename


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


@items_bp.route("/report", methods=["GET", "POST"])
@login_required
def report():
    today = date.today().isoformat()
    default_type = request.args.get("type")
    form = {
        "report_type": default_type if default_type in ("lost", "found") else "lost",
        "contact_type": "whatsapp",
    }

    if request.method == "POST":
        form = {k: request.form.get(k, "").strip() for k in
                ("report_type", "name", "category", "description", "color",
                 "location", "date", "contact_type", "contact")}
        errors = []

        if form["report_type"] not in ("lost", "found"):
            errors.append("Pilih jenis laporan (hilang atau ditemukan).")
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
            contact_value, contact_err = clean_contact(form["contact_type"], form["contact"])
            if contact_err:
                errors.append(contact_err)

        photo = request.files.get("photo")
        has_photo = photo is not None and photo.filename != ""
        if has_photo and not allowed_file(photo.filename):
            errors.append("Foto harus berformat JPG, PNG, atau WEBP.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("items/report.html", categories=CATEGORIES,
                                   form=form, today=today)

        item = Item(
            user_id=current_user.id,
            report_type=form["report_type"],
            name=form["name"],
            category=form["category"],
            description=form["description"],
            color=form["color"].lower() or None,
            location=form["location"],
            date=parsed_date,
            photo=save_photo(photo) if has_photo else None,
            contact_type=form["contact_type"],
            contact=contact_value,
            status="active",
        )
        db.session.add(item)
        db.session.commit()

        flash("Laporan berhasil dibuat!", "success")
        return redirect(url_for("dashboard.index"))

    return render_template("items/report.html", categories=CATEGORIES,
                           form=form, today=today)


@items_bp.app_errorhandler(413)
def file_too_large(e):
    flash("Ukuran foto maksimal 5 MB.", "danger")
    return redirect(url_for("items.report"))