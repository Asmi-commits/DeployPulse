import logging
from datetime import datetime, timedelta
from .extensions import db, mail
from .models import Endpoint, CheckResult, AlertLog, Notification
from flask_mail import Message

logger = logging.getLogger(__name__)


def evaluate(ep, result):
    from flask import current_app
    prev = (CheckResult.query.filter(CheckResult.endpoint_id == ep.id,
                                     CheckResult.id != result.id)
            .order_by(CheckResult.checked_at.desc()).first())

    kind = msg = None
    if not result.is_up and (prev is None or prev.is_up):
        kind = 'down'
        err = result.error or f'HTTP {result.status_code}'
        msg = f'{ep.name} is DOWN — {err}'
    elif result.is_up and prev and not prev.is_up:
        kind = 'up'
        msg = f'{ep.name} recovered — {result.response_ms:.0f}ms'
    elif result.is_up and result.response_ms:
        if result.response_ms > current_app.config['SLOW_MS']:
            kind = 'slow'
            msg = f'{ep.name} slow — {result.response_ms:.0f}ms'

    if kind:
        _fire(ep, kind, msg)


def _fire(ep, kind, msg):
    from flask import current_app
    cooldown = datetime.utcnow() - timedelta(minutes=current_app.config['ALERT_COOLDOWN'])
    recent = AlertLog.query.filter(AlertLog.endpoint_id == ep.id,
                                   AlertLog.kind == kind,
                                   AlertLog.sent_at >= cooldown).first()
    if recent:
        return

    emailed = False
    user = ep.owner
    should_email = (
        (kind == 'down' and user.notif_email_down) or
        (kind == 'up' and user.notif_email_up) or
        (kind == 'slow' and user.notif_email_slow)
    )
    if should_email and current_app.config.get('MAIL_USERNAME'):
        emailed = _send_email(user.email, ep, kind, msg)

    log = AlertLog(endpoint_id=ep.id, kind=kind, message=msg, emailed=emailed)
    db.session.add(log)

    notif_kind = {'down': 'danger', 'up': 'success', 'slow': 'warning'}.get(kind, 'info')
    notif = Notification(user_id=user.id, title=msg, kind=notif_kind,
                         link=f'/endpoint/{ep.id}')
    db.session.add(notif)
    db.session.commit()
    logger.warning(f'[ALERT] {kind}: {ep.name}')


def _send_email(to, ep, kind, msg):
    icons = {'down': '🔴', 'up': '✅', 'slow': '⚠️'}
    subjects = {'down': f'🔴 Down: {ep.name}', 'up': f'✅ Recovered: {ep.name}', 'slow': f'⚠️ Slow: {ep.name}'}
    try:
        m = Message(subjects.get(kind, 'Alert'), recipients=[to])
        m.body = msg
        m.html = f"""
        <div style="font-family:system-ui,sans-serif;max-width:480px;margin:0 auto;padding:24px;">
          <div style="background:#0d0d14;border-radius:12px;padding:28px;color:#e2e2ec;">
            <div style="font-size:24px;margin-bottom:12px;">{icons.get(kind,'ℹ️')}</div>
            <h2 style="margin:0 0 8px;font-size:18px;color:#fff;">{ep.name}</h2>
            <p style="color:#888;margin:0 0 16px;font-size:14px;">{ep.url}</p>
            <div style="background:#1a1a24;border-radius:8px;padding:14px;font-size:13px;color:#c0c0d8;">{msg}</div>
            <p style="margin:16px 0 0;font-size:11px;color:#555;">Sent by DeployPulse · <a href="#" style="color:#4a90f5;">Manage alerts</a></p>
          </div>
        </div>"""
        mail.send(m)
        return True
    except Exception as e:
        logger.error(f'Email failed: {e}')
        return False
