"""Smart Matching: cocokkan barang hilang milik pengguna dengan barang ditemukan.

Skor akhir 0-100 adalah rata-rata berbobot dari lima kriteria. Teks dan lokasi
dibandingkan dengan RapidFuzz sehingga salah ketik kecil tetap terdeteksi.
"""
from rapidfuzz import fuzz

from app.models import Item

WEIGHTS = {
    "text": 0.30,      # nama + deskripsi
    "category": 0.20,
    "color": 0.15,
    "location": 0.20,
    "date": 0.15,
}
MIN_SCORE = 50           # skor minimum (persen) supaya dianggap cocok
MAX_GAP_DAYS = 14        # barang ditemukan maksimal 14 hari setelah kehilangan
TOLERANCE_DAYS = 1       # toleransi bila tanggal temuan sehari sebelum tanggal hilang


def _norm(text):
    return (text or "").strip().lower()


def _components(lost, found):
    """Nilai 0-100 untuk tiap kriteria."""
    text = fuzz.token_set_ratio(_norm(f"{lost.name} {lost.description}"),
                                _norm(f"{found.name} {found.description}"))
    category = 100 if _norm(lost.category) == _norm(found.category) else 0

    lost_color, found_color = _norm(lost.color), _norm(found.color)
    # Dua warna kosong TIDAK dianggap cocok (fuzz.ratio("", "") bernilai 100).
    color = fuzz.ratio(lost_color, found_color) if lost_color and found_color else 0

    location = fuzz.token_set_ratio(_norm(lost.location), _norm(found.location))

    # Barang ditemukan sebaiknya pada/sesudah tanggal hilang, paling lama 14 hari.
    gap = (found.date - lost.date).days
    if gap < -TOLERANCE_DAYS or gap > MAX_GAP_DAYS:
        date_score = 0
    else:
        date_score = 100 - max(gap, 0) * 100 / MAX_GAP_DAYS

    return {"text": text, "category": category, "color": color,
            "location": location, "date": date_score}


def similarity(lost, found):
    """Skor akhir (0-100) antara laporan hilang dan laporan ditemukan."""
    parts = _components(lost, found)
    return sum(parts[k] * w for k, w in WEIGHTS.items())


def _reasons(parts):
    reasons = []
    if parts["category"] == 100:
        reasons.append("Kategori sama")
    if parts["color"] >= 80:
        reasons.append("Warna sama")
    if parts["location"] >= 80:
        reasons.append("Lokasi sama")
    if parts["text"] >= 60:
        reasons.append("Nama/deskripsi mirip")
    if parts["date"] >= 50:
        reasons.append("Tanggal berdekatan")
    return reasons


def get_recommendations_for_user(user_id, limit=3):
    """Rekomendasi barang ditemukan untuk barang hilang milik user.

    Returns:
        list of dict: match, my_item, score (persen), reasons (skor tertinggi dulu).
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
            parts = _components(lost, found)
            score = sum(parts[k] * w for k, w in WEIGHTS.items())
            if score < MIN_SCORE:
                continue
            current = best.get(found.id)
            if current is None or score > current["score"]:
                best[found.id] = {
                    "match": found,        # dibaca template: r.match
                    "my_item": lost,       # dibaca template: r.my_item
                    "score": round(score), # persen, dibaca template: r.score
                    "reasons": _reasons(parts),
                }

    ranked = sorted(best.values(), key=lambda r: r["score"], reverse=True)
    return ranked[:limit]