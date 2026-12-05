"""Blueprint reports: halaman My Reports dan Profile.

Perubahan status selalu lewat services.claim_flow agar tetap sinkron
dengan data klaim. Edit laporan ditangani items.edit (bukan di sini).
"""
from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request, abort)
from flask_login import login_required, current_user
from sqlalchemy import func
from sqlalchemy.orm import selectinload

from app import db
from app.models import Item, Claim
from app.services import claim_flow
from app.services.item_form import STATUS_LABELS, delete_photo

reports_bp = Blueprint("reports", __name__)


def get_own_item(item_id):
    """Ambil laporan milik user. 404 bila tidak ada, 403 bila bukan miliknya."""
    item = Item.query.get_or_404(item_id)
    if item.user_id != current_user.id:
        abort(403)
    return item


# ------------------------------------------------------------ MY REPORTS
@reports_bp.route("/reports")
@login_required
def my_reports():
    items = (Item.query.options(selectinload(Item.claims))
             .filter_by(user_id=current_user.id)
             .order_by(Item.created_at.desc())
             .all())
    return render_template("reports/my_reports.html", items=items,
                           status_labels=STATUS_LABELS)


@reports_bp.route("/reports/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_report(item_id):
    item = get_own_item(item_id)

    if item.status == "claim_pending":
        flash("Laporan tidak bisa dihapus selama ada klaim aktif.", "warning")
        return redirect(url_for("reports.my_reports"))

    photo = item.photo
    db.session.delete(item)          # klaim ikut terhapus (cascade)
    db.session.commit()
    delete_photo(photo)              # hapus file setelah commit berhasil
    flash("Laporan berhasil dihapus.", "success")
    return redirect(url_for("reports.my_reports"))


@reports_bp.route("/reports/<int:item_id>/status", methods=["POST"])
@login_required
def update_status(item_id):
    """Ubah status secara manual, hanya dua jalur yang diizinkan:
    - belum selesai -> resolved
    - resolved -> active (jika tidak ada klaim disetujui)
    Status claim_pending hanya muncul otomatis dari pengajuan klaim.
    """
    item = get_own_item(item_id)
    new_status = request.form.get("status", "")

    if new_status == "resolved" and item.status != "resolved":
        claim_flow.resolve(item)
        flash("Laporan ditandai selesai.", "success")
    elif new_status == "active" and item.status == "resolved":
        if claim_flow.reopen(item):
            flash("Laporan dibuka kembali.", "info")
        else:
            flash("Tidak bisa dibuka kembali karena ada klaim yang disetujui.",
                  "warning")
    else:
        flash("Perubahan status tidak valid.", "danger")
    return redirect(url_for("reports.my_reports"))


# --------------------------------------------------------------- PROFILE
@reports_bp.route("/profile")
@login_required
def profile():
    uid = current_user.id

    # Satu query untuk semua hitungan laporan (jenis x status)
    rows = (db.session.query(Item.report_type, Item.status, func.count(Item.id))
            .filter(Item.user_id == uid)
            .group_by(Item.report_type, Item.status)
            .all())
    stats = {"total": 0, "lost": 0, "found": 0,
             "active": 0, "claim_pending": 0, "resolved": 0}
    for report_type, status, n in rows:
        stats["total"] += n
        stats[report_type] = stats.get(report_type, 0) + n
        stats[status] = stats.get(status, 0) + n
    stats["done_pct"] = (round(stats["resolved"] / stats["total"] * 100)
                         if stats["total"] else 0)

    # Klaim yang saya ajukan ke barang orang lain
    my_claims = Claim.query.filter_by(claimant_id=uid).all()
    claim_stats = {
        "total": len(my_claims),
        "approved": sum(1 for c in my_claims if c.status == "approved"),
    }

    # Klaim masuk yang menunggu keputusan saya (sebagai penemu)
    incoming = (Claim.query.join(Item, Claim.item_id == Item.id)
                .filter(Item.user_id == uid, Claim.status == "pending")
                .count())

    recent = (Item.query.filter_by(user_id=uid)
              .order_by(Item.created_at.desc()).limit(5).all())

    return render_template("reports/profile.html", stats=stats,
                           claim_stats=claim_stats, incoming=incoming,
                           recent=recent)