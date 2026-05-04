from datetime import datetime, timedelta
from flask_login import UserMixin
from .extensions import db, bcrypt, login_manager


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    username = db.Column(db.String(40), unique=True, nullable=False, index=True)
    display_name = db.Column(db.String(80))
    password_hash = db.Column(db.String(200), nullable=False)
    avatar = db.Column(db.String(200), default='default.png')
    bio = db.Column(db.String(300))
    timezone = db.Column(db.String(60), default='UTC')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    # Notification prefs
    notif_email_down = db.Column(db.Boolean, default=True)
    notif_email_up = db.Column(db.Boolean, default=True)
    notif_email_slow = db.Column(db.Boolean, default=False)
    notif_email_weekly = db.Column(db.Boolean, default=True)

    endpoints = db.relationship('Endpoint', back_populates='owner', cascade='all, delete-orphan', lazy='dynamic')
    notifications = db.relationship('Notification', back_populates='user', cascade='all, delete-orphan', lazy='dynamic')

    def set_password(self, pw):
        self.password_hash = bcrypt.generate_password_hash(pw).decode('utf-8')

    def check_password(self, pw):
        return bcrypt.check_password_hash(self.password_hash, pw)

    @property
    def unread_count(self):
        return self.notifications.filter_by(read=False).count()

    @property
    def endpoint_count(self):
        return self.endpoints.filter_by(is_active=True).count()

    @property
    def up_count(self):
        eps = self.endpoints.filter_by(is_active=True).all()
        return sum(1 for e in eps if e.is_up is True)

    @property
    def down_count(self):
        eps = self.endpoints.filter_by(is_active=True).all()
        return sum(1 for e in eps if e.is_up is False)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'display_name': self.display_name or self.username,
            'email': self.email,
            'avatar': self.avatar,
            'created_at': self.created_at.isoformat(),
        }


class Endpoint(db.Model):
    __tablename__ = 'endpoints'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    check_interval = db.Column(db.Integer, default=60)
    is_active = db.Column(db.Boolean, default=True)
    tag = db.Column(db.String(40))
    expected_status = db.Column(db.Integer, default=200)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    owner = db.relationship('User', back_populates='endpoints')
    checks = db.relationship('CheckResult', back_populates='endpoint', cascade='all, delete-orphan', lazy='dynamic')
    alerts = db.relationship('AlertLog', back_populates='endpoint', cascade='all, delete-orphan', lazy='dynamic')

    @property
    def latest(self):
        return self.checks.order_by(CheckResult.checked_at.desc()).first()

    @property
    def is_up(self):
        c = self.latest
        return c.is_up if c else None

    @property
    def uptime_pct(self, days=30):
        since = datetime.utcnow() - timedelta(days=days)
        total = self.checks.filter(CheckResult.checked_at >= since).count()
        if not total:
            return 100.0
        up = self.checks.filter(CheckResult.checked_at >= since, CheckResult.is_up == True).count()
        return round(up / total * 100, 2)

    @property
    def avg_ms(self):
        since = datetime.utcnow() - timedelta(hours=24)
        rows = self.checks.filter(CheckResult.checked_at >= since, CheckResult.response_ms.isnot(None)).all()
        if not rows:
            return None
        return round(sum(r.response_ms for r in rows) / len(rows), 1)

    def to_dict(self):
        c = self.latest
        return {
            'id': self.id, 'name': self.name, 'url': self.url,
            'is_up': self.is_up, 'uptime_pct': self.uptime_pct,
            'avg_ms': self.avg_ms, 'tag': self.tag,
            'last_checked': c.checked_at.isoformat() if c else None,
            'status_code': c.status_code if c else None,
        }


class CheckResult(db.Model):
    __tablename__ = 'check_results'
    id = db.Column(db.Integer, primary_key=True)
    endpoint_id = db.Column(db.Integer, db.ForeignKey('endpoints.id'), nullable=False)
    checked_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    is_up = db.Column(db.Boolean, nullable=False)
    status_code = db.Column(db.Integer)
    response_ms = db.Column(db.Float)
    error = db.Column(db.String(300))
    endpoint = db.relationship('Endpoint', back_populates='checks')


class AlertLog(db.Model):
    __tablename__ = 'alert_logs'
    id = db.Column(db.Integer, primary_key=True)
    endpoint_id = db.Column(db.Integer, db.ForeignKey('endpoints.id'), nullable=False)
    kind = db.Column(db.String(20), nullable=False)  # down, up, slow
    message = db.Column(db.String(400))
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    emailed = db.Column(db.Boolean, default=False)
    endpoint = db.relationship('Endpoint', back_populates='alerts')


class Notification(db.Model):
    __tablename__ = 'notifications'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    body = db.Column(db.String(400))
    kind = db.Column(db.String(20), default='info')  # info, warning, danger, success
    read = db.Column(db.Boolean, default=False)
    link = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', back_populates='notifications')

    def to_dict(self):
        return {
            'id': self.id, 'title': self.title, 'body': self.body,
            'kind': self.kind, 'read': self.read,
            'link': self.link, 'created_at': self.created_at.isoformat(),
        }
