from flask import Blueprint, render_template, abort
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from ..models import Endpoint, CheckResult, AlertLog, Notification
from ..monitor import uptime_history, response_series
from ..extensions import db
from sqlalchemy import func

dash_bp = Blueprint('dash', __name__)


@dash_bp.route('/')
@login_required
def index():
    eps = current_user.endpoints.order_by(Endpoint.name).all()
    total = len(eps)
    up = sum(1 for e in eps if e.is_up is True)
    down = sum(1 for e in eps if e.is_up is False)
    unknown = total - up - down

    since_24h = datetime.utcnow() - timedelta(hours=24)
    recent_alerts = (AlertLog.query
        .join(Endpoint).filter(Endpoint.user_id == current_user.id)
        .filter(AlertLog.sent_at >= since_24h)
        .order_by(AlertLog.sent_at.desc()).limit(8).all())

    notifications = (current_user.notifications
        .order_by(Notification.created_at.desc()).limit(5).all())

    # Global trend
    ep_ids = [e.id for e in eps]
    trend = []
    if ep_ids:
        since_1h = datetime.utcnow() - timedelta(hours=1)
        rows = (CheckResult.query
            .filter(CheckResult.endpoint_id.in_(ep_ids),
                    CheckResult.checked_at >= since_1h,
                    CheckResult.response_ms.isnot(None))
            .order_by(CheckResult.checked_at).all())
        buckets = {}
        for r in rows:
            key = r.checked_at.replace(second=0, microsecond=0)
            key = key.replace(minute=(key.minute // 5) * 5)
            buckets.setdefault(key.isoformat(), []).append(r.response_ms)
        trend = [{'t': k, 'avg': round(sum(v)/len(v), 1)} for k, v in sorted(buckets.items())]

    return render_template('dashboard/index.html',
        eps=eps, total=total, up=up, down=down, unknown=unknown,
        recent_alerts=recent_alerts, notifications=notifications, trend=trend)


@dash_bp.route('/endpoint/<int:eid>')
@login_required
def detail(eid):
    ep = Endpoint.query.get_or_404(eid)
    if ep.user_id != current_user.id:
        abort(403)
    history = uptime_history(eid, 30)
    series = response_series(eid, 24)
    recent = (CheckResult.query.filter_by(endpoint_id=eid)
              .order_by(CheckResult.checked_at.desc()).limit(50).all())
    alerts = (AlertLog.query.filter_by(endpoint_id=eid)
              .order_by(AlertLog.sent_at.desc()).limit(20).all())

    # Status distribution
    since_30d = datetime.utcnow() - timedelta(days=30)
    status_dist = (db.session.query(CheckResult.status_code, func.count(CheckResult.id))
        .filter(CheckResult.endpoint_id == eid, CheckResult.checked_at >= since_30d,
                CheckResult.status_code.isnot(None))
        .group_by(CheckResult.status_code).all())

    # Hourly stats
    hourly = []
    for h in range(23, -1, -1):
        h0 = datetime.utcnow().replace(minute=0, second=0, microsecond=0) - timedelta(hours=h)
        h1 = h0 + timedelta(hours=1)
        rows = CheckResult.query.filter(CheckResult.endpoint_id == eid,
            CheckResult.checked_at >= h0, CheckResult.checked_at < h1).all()
        t = len(rows); u = sum(1 for r in rows if r.is_up)
        hourly.append({'h': h0.strftime('%H'), 'pct': round(u/t*100, 0) if t else None})

    return render_template('dashboard/detail.html',
        ep=ep, history=history, series=series, recent=recent,
        alerts=alerts, status_dist=status_dist, hourly=hourly)
