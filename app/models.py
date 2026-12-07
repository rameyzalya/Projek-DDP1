from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, login_manager

def utcnow():
    """Waktu UTC tanpa tzinfo (datetime.utcnow() sudah deprecated di Python 3.12+)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    items = db.relationship("Item", backref="owner", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    report_type = db.Column(db.String(10), nullable=False)  # "lost" / "found"
    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    color = db.Column(db.String(50))
    location = db.Column(db.String(150), nullable=False)
    date = db.Column(db.Date, nullable=False)
    photo = db.Column(db.String(255))
    contact_type = db.Column(db.String(20), nullable=False, default="whatsapp")  # whatsapp / instagram
    contact = db.Column(db.String(100), nullable=False, default="")
    status = db.Column(db.String(20), default="active")  # active / claim_pending / resolved
    created_at = db.Column(db.DateTime, default=utcnow)

class Claim(db.Model):
    """Pengajuan klaim kepemilikan atas laporan barang ditemukan."""
    __tablename__ = "claims"

    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey(f"{Item.__tablename__}.id"),
                        nullable=False, index=True)
    claimant_id = db.Column(db.Integer, db.ForeignKey(f"{User.__tablename__}.id"),
                            nullable=False, index=True)
    proof = db.Column(db.Text, nullable=False)
    contact_type = db.Column(db.String(20), nullable=False)
    contact = db.Column(db.String(100), nullable=False)
    # pending | approved | rejected | cancelled
    status = db.Column(db.String(20), nullable=False, default="pending")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    decided_at = db.Column(db.DateTime)

    item = db.relationship(
        "Item",
        backref=db.backref("claims", cascade="all, delete-orphan",
                           order_by="Claim.created_at.desc()"),
    )
    claimant = db.relationship("User")


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
