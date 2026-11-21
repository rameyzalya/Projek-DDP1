from rapidfuzz import fuzz

WEIGHTS = {
    "text": 0.30,      # nama + deskripsi
    "category": 0.20,
    "color": 0.15,
    "location": 0.20,
    "date": 0.15,
}


def similarity(lost, found):
    """Hitung final score (0-100) antara laporan hilang dan ditemukan.
    TODO: lengkapi tiap kriteria."""
    text = fuzz.token_set_ratio(f"{lost.name} {lost.description}",
                                f"{found.name} {found.description}")
    category = 100 if lost.category == found.category else 0
    color = fuzz.ratio((lost.color or "").lower(), (found.color or "").lower())
    location = fuzz.token_set_ratio(lost.location, found.location)
    days = abs((lost.date - found.date).days)
    date = max(0, 100 - days * 10)  # makin dekat tanggalnya, makin tinggi

    return (text * WEIGHTS["text"] + category * WEIGHTS["category"]
            + color * WEIGHTS["color"] + location * WEIGHTS["location"]
            + date * WEIGHTS["date"])
