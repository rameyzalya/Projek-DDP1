from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, abort)
from flask_login import login_required, current_user

from app import db
from app.models import Item, Claim
from app.services import claim_flow
from app.services.item_form import CONTACT_TYPES, clean_contact

claims_bp = Blueprint("claims", __name__)

MIN_PROOF, MAX_PROOF = 10, 1000


def _to_detail(item_id):
    return redirect(url_for("items.detail", item_id=item_id))


def _own_item(item_id):
    item = db.get_or_404(Item, item_id)
    if item.user_id != current_user.id:
        abort(403)
    return item


def _claim_for_finder(claim_id):
    """Klaim yang masuk ke laporan milik user yang sedang login."""
    claim = db.get_or_404(Claim, claim_id)
    if claim.item.user_id != current_user.id:
        abort(403)
    return claim


# ---------------------------------------------------------- ajukan klaim
@claims_bp.route("/items/<int:item_id>/claim", methods=["GET", "POST"])
@login_required
def new(item_id):
    item = db.get_or_404(Item, item_id)
    ok, reason = claim_flow.can_claim(item, current_user)
    if not ok:
        flash(reason, "warning")
        return _to_detail(item.id)

    form = {"proof": "", "contact_type": "whatsapp", "contact": ""}
    if request.method == "POST":
        form = {k: request.form.get(k, "").strip() for k in form}
        errors = []

        if len(form["proof"]) < MIN_PROOF:
            errors.append(f"Bukti kepemilikan minimal {MIN_PROOF} karakter.")
        elif len(form["proof"]) > MAX_PROOF:
            errors.append(f"Bukti kepemilikan maksimal {MAX_PROOF} karakter.")

        contact = ""
        if form["contact_type"] not in CONTACT_TYPES:
            errors.append("Pilih jenis kontak (WhatsApp atau Instagram).")
        else:
            contact, err = clean_contact(form["contact_type"], form["contact"])
            if err:
                errors.append(err)

        if not errors:
            claim_flow.create_claim(item, current_user, form["proof"],
                                    form["contact_type"], contact)
            flash("Klaim terkirim. Tunggu pemilik laporan memverifikasi.", "success")
            return _to_detail(item.id)

        for e in errors:
            flash(e, "danger")

    return render_template("claims/new.html", item=item, form=form,
                           min_proof=MIN_PROOF, max_proof=MAX_PROOF)


# ---------------------------------------------- keputusan oleh penemu
@claims_bp.route("/claims/<int:claim_id>/approve", methods=["POST"])
@login_required
def approve(claim_id):
    claim = _claim_for_finder(claim_id)
    if claim.status != "pending":
        flash("Klaim ini sudah diproses.", "warning")
    else:
        claim_flow.approve(claim)
        flash("Klaim disetujui. Hubungi pengklaim untuk menyerahkan barang.", "success")
    return _to_detail(claim.item_id)


@claims_bp.route("/claims/<int:claim_id>/reject", methods=["POST"])
@login_required
def reject(claim_id):
    claim = _claim_for_finder(claim_id)
    if claim.status != "pending":
        flash("Klaim ini sudah diproses.", "warning")
    else:
        claim_flow.reject(claim)
        flash("Klaim ditolak.", "info")
    return _to_detail(claim.item_id)


# ------------------------------------------------- batal oleh pengklaim
@claims_bp.route("/claims/<int:claim_id>/cancel", methods=["POST"])
@login_required
def cancel(claim_id):
    claim = db.get_or_404(Claim, claim_id)
    if claim.claimant_id != current_user.id:
        abort(403)
    if claim.status not in claim_flow.LIVE or claim.item.status == "resolved":
        flash("Klaim ini tidak bisa dibatalkan.", "warning")
    else:
        claim_flow.cancel(claim)
        flash("Klaim dibatalkan.", "info")
    return _to_detail(claim.item_id)


# ------------------------------------------- selesai / buka kembali
@claims_bp.route("/items/<int:item_id>/resolve", methods=["POST"])
@login_required
def resolve_item(item_id):
    item = _own_item(item_id)
    if item.status == "resolved":
        flash("Laporan sudah berstatus selesai.", "warning")
    else:
        claim_flow.resolve(item)
        flash("Laporan ditandai selesai. Semoga barangnya kembali dengan aman!", "success")
    return _to_detail(item.id)


@claims_bp.route("/items/<int:item_id>/reopen", methods=["POST"])
@login_required
def reopen_item(item_id):
    item = _own_item(item_id)
    if claim_flow.reopen(item):
        flash("Laporan dibuka kembali.", "info")
    else:
        flash("Laporan ini tidak bisa dibuka kembali.", "warning")
    return _to_detail(item.id)