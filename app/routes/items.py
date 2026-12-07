from datetime import date

from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, abort)
from flask_login import login_required, current_user

from app import db
from app.models import Item
from app.services import claim_flow
from app.services.item_form import (
    CATEGORIES, STATUS_LABELS, read_form, validate,
    has_file, save_photo, delete_photo,
)

items_bp = Blueprint("items", __name__)


def _get_own_item(item_id):
    """Ambil item; 404 bila tidak ada, 403 bila bukan milik pengguna."""
    item = Item.query.get_or_404(item_id)
    if item.user_id != current_user.id:
        abort(403)
    return item


def _form_from_item(item):
    return {
        "report_type": item.report_type, "name": item.name,
        "category": item.category, "description": item.description,
        "color": item.color or "", "location": item.location,
        "date": item.date.isoformat(), "contact_type": item.contact_type,
        "contact": item.contact,
    }


# ---------------------------------------------------------------- CREATE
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
        form = read_form(request.form)
        photo = request.files.get("photo")
        data, errors = validate(form, photo)
        if form["report_type"] not in ("lost", "found"):
            errors.insert(0, "Pilih jenis laporan (hilang atau ditemukan).")

        if not errors:
            item = Item(
                user_id=current_user.id,
                report_type=form["report_type"],
                status="active",
                photo=save_photo(photo) if has_file(photo) else None,
                **data,
            )
            db.session.add(item)
            db.session.commit()
            flash("Laporan berhasil dibuat!", "success")
            return redirect(url_for("dashboard.index"))

        for e in errors:
            flash(e, "danger")

    return render_template("items/report.html", categories=CATEGORIES,
                           form=form, today=today)


# ---------------------------------------------------------------- READ
@items_bp.route("/items/<int:item_id>")
@login_required
def detail(item_id):
    item = Item.query.get_or_404(item_id)
    is_owner = item.user_id == current_user.id

    ctx = {"my_claim": None, "can_claim": False, "claim_reason": None,
           "can_reopen": False}
    if is_owner:
        ctx["can_reopen"] = claim_flow.can_reopen(item)
    elif item.report_type == "found":
        ctx["my_claim"] = claim_flow.my_claim(item, current_user)
        ctx["can_claim"], ctx["claim_reason"] = claim_flow.can_claim(item, current_user)

    return render_template("items/detail.html", item=item, is_owner=is_owner,
                           STATUS_LABELS=STATUS_LABELS, **ctx)


# ---------------------------------------------------------------- UPDATE
@items_bp.route("/items/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def edit(item_id):
    item = _get_own_item(item_id)

    # Dicek di GET dan POST: klaim bisa masuk saat form sedang terbuka.
    if item.status != "active":
        flash("Laporan hanya bisa diedit saat berstatus 'Masih dicari' dan tanpa "
              "klaim aktif. Jika sudah selesai, buka kembali laporannya dulu.",
              "warning")
        return redirect(url_for("items.detail", item_id=item.id))

    form = _form_from_item(item)

    if request.method == "POST":
        form = read_form(request.form)
        photo = request.files.get("photo")
        data, errors = validate(form, photo)

        if not errors:
            for key, value in data.items():   # hanya field hasil validasi
                setattr(item, key, value)

            old_photo = None
            if has_file(photo):
                old_photo, item.photo = item.photo, save_photo(photo)
            elif request.form.get("remove_photo"):
                old_photo, item.photo = item.photo, None

            db.session.commit()
            delete_photo(old_photo)  # hapus file lama setelah commit sukses
            flash("Laporan berhasil diperbarui.", "success")
            return redirect(url_for("items.detail", item_id=item.id))

        for e in errors:
            flash(e, "danger")

    return render_template("items/edit.html", item=item, form=form,
                           categories=CATEGORIES,
                           today=date.today().isoformat())


# ---------------------------------------------------------------- DELETE
@items_bp.route("/items/<int:item_id>/delete", methods=["POST"])
@login_required
def delete(item_id):
    item = _get_own_item(item_id)
    if item.status == "claim_pending":
        flash("Laporan tidak bisa dihapus selama ada klaim aktif. "
              "Putuskan klaimnya dulu.", "warning")
        return redirect(url_for("items.detail", item_id=item.id))

    photo = item.photo
    db.session.delete(item)       # klaim ikut terhapus (cascade)
    db.session.commit()
    delete_photo(photo)
    flash("Laporan dihapus.", "info")
    return redirect(url_for("dashboard.index"))


@items_bp.app_errorhandler(413)
def file_too_large(e):
    flash("Ukuran foto maksimal 5 MB.", "danger")
    return redirect(request.referrer or url_for("items.report"))