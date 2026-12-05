"""Smart Matching: cocokkan barang hilang milik pengguna dengan barang ditemukan.

Setiap pasangan (barang hilang milik user, barang ditemukan orang lain) diberi
skor berdasarkan kategori, warna, nama, lokasi, deskripsi, dan tanggal.
"""

import re
from datetime import timedelta

from app.models import Item

MIN_SCORE = 4    # skor minimum supaya dianggap cocok
MAX_SCORE = 13   # total bobot maksimal, dipakai untuk persentase

STOPWORDS = {
    "dan", "yang", "di", "ke", "dari", "dengan", "untuk", "ini", "itu",
    "warna", "merk", "ukuran", "kecil", "besar", "milik", "saya", "ada",
}


def _tokens(text):
    """Pecah teks jadi kumpulan kata kunci (huruf kecil, tanpa stopword)."""
    words = re.findall(r"\w+", (text or "").lower())
    return {w for w in words if len(w) >= 3 and w not in STOPWORDS}


def _same(a, b):
    a, b = (a or "").strip().lower(), (b or "").strip().lower()
    return bool(a) and a == b


def _score(lost, found):
    """Hitung skor kecocokan dan alasan-alasannya."""
    score, reasons = 0, []

    if _same(lost.category, found.category):
        score += 3
        reasons.append("Kategori sama")
    if _same(lost.color, found.color):
        score += 2
        reasons.append("Warna sama")
    if _same(lost.location, found.location):
        score += 2
        reasons.append("Lokasi sama")

    name_overlap = _tokens(lost.name) & _tokens(found.name)
    if name_overlap:
        score += min(4, len(name_overlap) * 2)
        reasons.append("Nama mirip")

    desc_overlap = (_tokens(lost.description) & _tokens(found.description)) - name_overlap
    if len(desc_overlap) >= 2:
        score += 1
        reasons.append("Deskripsi mirip")

    # Barang ditemukan sebaiknya tidak lebih lama dari 14 hari sebelum
    # tanggal kehilangan, dan tidak jauh sesudahnya.
    if lost.date and found.date:
        if lost.date - timedelta(days=1) <= found.date <= lost.date + timedelta(days=14):
            score += 1
            reasons.append("Tanggal berdekatan")

    return score, reasons


def get_recommendations_for_user(user_id, limit=3):
    """Kembalikan rekomendasi barang ditemukan untuk barang hilang milik user.

    Returns:
        list of dict: found, lost, score, percent, reasons (urut skor tertinggi).
    """
    my_lost = (Item.query
               .filter(Item.user_id == user_id,
                       Item.report_type == "lost",
                       Item.status != "resolved")
               .all())
    if not my_lost:
        return []

    candidates = (Item.query
                  .filter(Item.report_type == "found",
                          Item.status != "resolved",
                          Item.user_id != user_id)
                  .all())

    best = {}  # id barang ditemukan -> rekomendasi terbaiknya
    for lost in my_lost:
        for found in candidates:
            score, reasons = _score(lost, found)
            if score < MIN_SCORE:
                continue
            current = best.get(found.id)
            if current is None or score > current["points"]:
                best[found.id] = {
                    "match": found,            # dibaca template: r.match
                    "my_item": lost,           # dibaca template: r.my_item
                    "score": min(100, round(score / MAX_SCORE * 100)),  # persen, dibaca r.score
                    "points": score,           # poin mentah, untuk pengurutan
                    "reasons": reasons,
                }

    ranked = sorted(best.values(), key=lambda r: r["points"], reverse=True)
    return ranked[:limit]