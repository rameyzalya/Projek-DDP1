import re
from flask import Blueprint, render_template, redirect, url_for, flash, request
from sqlalchemy.exc import IntegrityError
from flask_login import login_user, logout_user, current_user
from app import db
from app.models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not name or not email or not password:
            flash("Semua kolom wajib diisi.", "danger")
        elif len(name) > 100:
            flash("Nama maksimal 100 karakter.", "danger")
        elif len(email) > 120 or not EMAIL_RE.fullmatch(email):
            flash("Format email tidak valid.", "danger")
        elif len(password) < 8:
            flash("Password minimal 8 karakter.", "danger")
        elif password != confirm:
            flash("Konfirmasi password tidak sama.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("Email sudah terdaftar.", "danger")
        else:
            user = User(name=name, email=email)
            user.set_password(password)
            db.session.add(user)
            try:
                db.session.commit()
            except IntegrityError:   # dua pendaftar dengan email sama bersamaan
                db.session.rollback()
                flash("Email sudah terdaftar.", "danger")
            else:
                login_user(user)   # langsung masuk, tanpa login ulang
                flash(f"Selamat datang, {user.name.split(' ')[0]}! Akunmu sudah dibuat.", "success")
                return redirect(url_for("dashboard.index"))

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(user)
            next_url = request.args.get("next", "")
            # hanya terima path internal agar tidak jadi open redirect
            if next_url.startswith("/") and not next_url.startswith("//"):
                return redirect(next_url)
            return redirect(url_for("dashboard.index"))

        flash("Email atau password salah.", "danger")

    return render_template("auth/login.html")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    logout_user()
    flash("Kamu sudah logout.", "info")
    return redirect(url_for("auth.login"))
