import os
from datetime import datetime
from flask import (Blueprint, render_template, redirect, url_for, flash, request, abort, current_app)
from flask_login import login_required, current_user
from app import db
from app.models import Item

reports_bp = Blueprint("reports", __name__)

STATUS_LABELS = {
    "active": "Active",
    "claim_pending": "Claim Pending",
    "resolved": "Resolved",
}

def get_own_item(item_id):
    """Ambil laporan milik user yang login. Kalau bukan milik user, return 403 Forbidden."""
    item = Item.query.get_or_404(item_id)
    if item.user_id != current_user.id:
        abort(403)
    return item

@reports_bp.route("/reports/<int:item_id>")
@login_required
def view_report(item_id):
    item = get_own_item(item_id)
    return render_template("report/view_report.html",
                           item=item, status_labels=STATUS_LABELS)

@reports_bp.route("/reports")
@login_required
def my_reports():
    items = (
        Item.query.filter_by(user_id=current_user.id)
        .order_by(Item.created_at.desc())
        .all()
    )

    return render_template("reports/my_reports.html", items=items, status_labels=STATUS_LABELS)

@reports_bp.route("/reports/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def edit_report(item_id):
    item = get_own_item(item_id)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        color = request.form.get("color", "").strip()
        location = request.form.get("location", "").strip()
        date_found_str = request.form.get("date_found", "").strip()

        try:
            date_found = datetime.strptime(date_found_str, "%Y-%m-%d").date()
        except ValueError:
            date_found = None
        if not (name and category and description and color and location and date_found):
            flash("All fields are required.", "danger")
        else:
            item.name = name
            item.category = category
            item.description = description
            item.color = color
            item.location = location
            item.date_found = date_found
            db.session.commit()
            flash("Report updated successfully.", "success")
            return redirect(url_for("reports.my_reports"))
    return render_template("reports/edit_report.html", item=item)

@reports_bp.route("/reports/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_report(item_id):
    item = get_own_item(item_id)

    if item.photo:
        folder = current_app.config["UPLOAD_FOLDER"]
        if folder:
            photo_path = os.path.join(folder, item.photo)
            if os.path.exists(photo_path):
                os.remove(photo_path)
    db.session.delete(item)
    db.session.commit()
    flash("Laporan berhasil dihapus.", "success")
    return redirect(url_for("reports.my_reports"))

@reports_bp.route("/reports/<int:item_id>/claim", methods=["POST"])
@login_required
def update_status(item_id):
    item = get_own_item(item_id)
    new_status = request.form.get("status")

    if new_status not in STATUS_LABELS:
        flash("Status tidak valid.", "danger")
    else:
        item.status = new_status
        db.session.commit()
        flash(f"Status laporan diperbarui menjadi '{STATUS_LABELS[new_status]}'.",
              "success")
    return redirect(url_for("reports.my_reports"))

@reports_bp.route("/profile")
@login_required
def profile():
    mine = Item.query.filter_by(user_id=current_user.id)

    stats = {
        "total": mine.count(),
        "lost": mine.filter_by(report_type="lost").count(),
        "found": mine.filter_by(report_type="found").count(),
        "resolved": mine.filter_by(status="resolved").count(),
    }
    recent = mine.order_by(Item.created_at.desc()).limit(5).all()

    views = current_app.view_functions
    has = {
        "report": "items.report" in views,
        "detail": "items.detail" in views,
        "my_reports": "reports.my_reports" in views,
    }

    return render_template("reports/profile.html",
                           stats=stats, recent=recent, has=has)