"""Blueprint dashboard.

Halaman utama setelah login (/dashboard). Menampilkan statistik, rekomendasi
Smart Matching, daftar barang hilang (fitur utama, dengan pencarian, filter,
urutan, dan pagination), barang ditemukan, serta laporan milik pengguna.
"""

from datetime import date, timedelta
from flask import Blueprint, render_template, current_app, request, url_for
from flask_login import login_required, current_user
from sqlalchemy import or_, func
from sqlalchemy.orm import joinedload
from app import db
from app.models import Item

dashboard_bp = Blueprint("dashboard", __name__)

PER_PAGE = 9      # jumlah kartu barang hilang per halaman
FOUND_LIMIT = 4   # jumlah kartu barang ditemukan di dashboard

WAKTU = {"7": "7 hari terakhir", "30": "30 hari terakhir", "90": "3 bulan terakhir"}
STATUS = {"active": "Masih dicari", "claim_pending": "Klaim diproses", "resolved": "Sudah kembali"}
URUTAN = {"terbaru": "Terbaru", "terlama": "Terlama", "nama": "Nama A-Z"}


def _read_filters():
    """Baca dan validasi parameter filter dari URL (request.args).

    Nilai yang tidak valid (mis. waktu atau status di luar pilihan) diganti
    string kosong, dan urutan yang tidak valid kembali ke 'terbaru'.

    Returns:
        dict dengan kunci q, kategori, lokasi, warna, waktu, status, urut.
    """
    a = request.args
    waktu = a.get("waktu", "")
    status = a.get("status", "")
    urut = a.get("urut", "terbaru")

    return {
            "q": a.get("q", "").strip()[:60],
            "kategori": a.get("kategori", "").strip(),
            "lokasi": a.get("lokasi", "").strip(),
            "warna": a.get("warna", "").strip().lower(),
            "waktu": waktu if waktu in WAKTU else "",
            "status": status if status in STATUS else "",
            "urut": urut if urut in URUTAN else "terbaru",
        }


def _options(column, lower=False):
    """Daftar nilai unik dari database untuk pilihan filter."""
    values = set()
    for (v,) in db.session.query(column).distinct():
        v = (v or "").strip()
        if v:
            values.add(v.lower() if lower else v)
    return sorted(values, key=str.lower)


def _apply_filters(query, f):
    if f["q"]:
        q = f["q"].replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        like = f"%{q}%"
        query = query.filter(or_(
            Item.name.ilike(like, escape="\\"),
            Item.description.ilike(like, escape="\\"),
            Item.location.ilike(like, escape="\\"),
            Item.color.ilike(like, escape="\\"),
            Item.category.ilike(like, escape="\\"),
        ))
    if f["kategori"]:
        query = query.filter(Item.category == f["kategori"])
    if f["lokasi"]:
        query = query.filter(Item.location == f["lokasi"])
    if f["warna"]:
        query = query.filter(func.lower(Item.color) == f["warna"])
    if f["waktu"]:
        query = query.filter(Item.date >= date.today() - timedelta(days=int(f["waktu"])))
    return query


def _get_recommendations(user_id):
    """Rekomendasi Smart Matching. Kosong bila gagal dimuat atau error."""
    try:
        from app.services.matching import get_recommendations_for_user
    except ImportError:   # mis. library RapidFuzz diblokir Windows (lihat README)
        current_app.logger.exception("Smart Matching tidak bisa dimuat")
        return []
    try:
        return get_recommendations_for_user(user_id, limit=3)
    except Exception:
        current_app.logger.exception("Smart Matching gagal dijalankan")
        return []


@dashboard_bp.route("/dashboard")
@login_required
def index():
    f = _read_filters()
    clean = {k: v for k, v in f.items() if v and not (k == "urut" and v == "terbaru")}

    # ---- Barang HILANG (fitur utama): filter + urutan + halaman
    lost_q = Item.query.options(joinedload(Item.owner)).filter(Item.report_type == "lost")
    if f["status"]:
        lost_q = lost_q.filter(Item.status == f["status"])
    else:
        lost_q = lost_q.filter(Item.status != "resolved")
    lost_q = _apply_filters(lost_q, f)
    if f["urut"] == "terlama":
        lost_q = lost_q.order_by(Item.created_at.asc())
    elif f["urut"] == "nama":
        lost_q = lost_q.order_by(func.lower(Item.name))
    else:
        lost_q = lost_q.order_by(Item.created_at.desc())
    page = request.args.get("page", 1, type=int)
    pagination = lost_q.paginate(page=page, per_page=PER_PAGE, error_out=False)

    # ---- Barang DITEMUKAN: ikut pencarian, tampil ringkas
    found_q = (Item.query.options(joinedload(Item.owner))
               .filter(Item.report_type == "found", Item.status != "resolved"))
    found_q = _apply_filters(found_q, f).order_by(Item.created_at.desc())
    found_total = found_q.count()
    found = found_q.limit(FOUND_LIMIT).all()

    # ---- Laporan saya + statistik
    my_items = (Item.query.options(joinedload(Item.owner))
                .filter_by(user_id=current_user.id)
                .order_by(Item.created_at.desc()).limit(4).all())
    open_items = Item.query.filter(Item.status != "resolved")
    stats = {
        "lost": open_items.filter_by(report_type="lost").count(),
        "found": open_items.filter_by(report_type="found").count(),
        "mine": Item.query.filter_by(user_id=current_user.id).count(),
        "resolved": Item.query.filter_by(status="resolved").count(),
    }

    # ---- Pil kategori, chip filter aktif
    def link(params):
        return url_for("dashboard.index", _anchor="barang-hilang", **params)

    no_kat = {k: v for k, v in clean.items() if k != "kategori"}
    pills = [{"name": "Semua", "url": link(no_kat), "active": not f["kategori"]}]
    for c in _options(Item.category):
        pills.append({"name": c, "url": link({**no_kat, "kategori": c}), "active": f["kategori"] == c})

    labels = {"q": "Cari", "kategori": "Kategori", "lokasi": "Lokasi",
              "warna": "Warna", "waktu": "Waktu", "status": "Status"}
    shown = {"waktu": WAKTU, "status": STATUS}
    chips = []
    for key in ("q", "kategori", "lokasi", "warna", "waktu", "status"):
        if clean.get(key):
            text = shown.get(key, {}).get(clean[key], clean[key])
            rest = {k: v for k, v in clean.items() if k != key}
            chips.append({"label": f"{labels[key]}: {text}", "url": link(rest)})

    # ---- Cek fitur milik anggota lain sudah ada atau belum
    views = current_app.view_functions
    has = {
        "report": "items.report" in views,
        "browse": "items.browse" in views,
        "detail": "items.detail" in views,
        "my_reports": "reports.my_reports" in views,
    }

    return render_template(
        "dashboard/index.html",
        f=f, clean=clean, chips=chips, pills=pills,
        options={"lokasi": _options(Item.location),
                 "warna": _options(Item.color, lower=True)},
        WAKTU=WAKTU, STATUS=STATUS, URUTAN=URUTAN,
        pagination=pagination, lost_total=pagination.total,
        found=found, found_total=found_total,
        my_items=my_items, stats=stats,
        recommendations=_get_recommendations(current_user.id),
        has=has, today=date.today(),
    )
