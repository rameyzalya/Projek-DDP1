"""Alur klaim dan status laporan.

Satu-satunya tempat status Item dan Claim diubah, supaya aturannya konsisten.
Setiap fungsi yang mengubah data langsung melakukan commit.
"""
from datetime import datetime

from app import db
from app.models import Claim

LIVE = ("pending", "approved")   # klaim yang masih berlaku
MAX_ATTEMPTS = 3                 # batas pengajuan per user per barang


def _now():
    return datetime.utcnow()


# ------------------------------------------------------------ query helper
def approved_claim(item):
    return next((c for c in item.claims if c.status == "approved"), None)


def my_claim(item, user):
    """Klaim terbaru milik user atas barang ini (status apa pun), atau None."""
    return next((c for c in item.claims if c.claimant_id == user.id), None)


def can_claim(item, user):
    """Return (boleh, alasan_bila_tidak)."""
    if item.report_type != "found":
        return False, "Hanya barang yang ditemukan yang bisa diklaim."
    if item.user_id == user.id:
        return False, "Kamu tidak bisa mengklaim laporanmu sendiri."
    if item.status == "resolved":
        return False, "Laporan ini sudah selesai."
    if approved_claim(item):
        return False, "Barang ini sudah memiliki klaim yang disetujui."
    mine = [c for c in item.claims if c.claimant_id == user.id]
    if any(c.status in LIVE for c in mine):
        return False, "Kamu sudah mengajukan klaim untuk barang ini."
    if len(mine) >= MAX_ATTEMPTS:
        return False, "Batas pengajuan klaim untuk barang ini sudah tercapai."
    return True, None


def can_reopen(item):
    return item.status == "resolved" and approved_claim(item) is None


# ------------------------------------------------------------ transisi
def _sync_status(item):
    """Status laporan mengikuti klaim yang masih berlaku."""
    if item.status == "resolved":
        return
    live = any(c.status in LIVE for c in item.claims)
    item.status = "claim_pending" if live else "active"


def create_claim(item, user, proof, contact_type, contact):
    claim = Claim(item=item, claimant_id=user.id, proof=proof,
                  contact_type=contact_type, contact=contact)
    db.session.add(claim)
    _sync_status(item)
    db.session.commit()
    return claim


def approve(claim):
    now = _now()
    claim.status, claim.decided_at = "approved", now
    for other in claim.item.claims:
        if other is not claim and other.status == "pending":
            other.status, other.decided_at = "rejected", now
    _sync_status(claim.item)
    db.session.commit()


def reject(claim):
    claim.status, claim.decided_at = "rejected", _now()
    _sync_status(claim.item)
    db.session.commit()


def cancel(claim):
    claim.status, claim.decided_at = "cancelled", _now()
    _sync_status(claim.item)
    db.session.commit()


def resolve(item):
    """Tandai selesai. Klaim yang belum diputuskan otomatis ditolak."""
    now = _now()
    for c in item.claims:
        if c.status == "pending":
            c.status, c.decided_at = "rejected", now
    item.status = "resolved"
    db.session.commit()


def reopen(item):
    if not can_reopen(item):
        return False
    item.status = "active"
    db.session.commit()
    return True