import time
import requests
import logging
from datetime import datetime, timedelta
from .extensions import db
from .models import Endpoint, CheckResult

logger = logging.getLogger(__name__)
_last_checked = {}


def check_endpoint(ep):
    from flask import current_app
    timeout = current_app.config['CHECK_TIMEOUT']
    start = time.perf_counter()
    result = CheckResult(endpoint_id=ep.id, checked_at=datetime.utcnow())
    try:
        r = requests.get(ep.url, timeout=timeout, allow_redirects=True,
                         headers={'User-Agent': 'DeployPulse/2.0'})
        ms = (time.perf_counter() - start) * 1000
        result.status_code = r.status_code
        result.response_ms = round(ms, 2)
        result.is_up = r.status_code < 400
    except requests.exceptions.Timeout:
        result.is_up = False
        result.error = f'Timeout after {timeout}s'
    except requests.exceptions.ConnectionError as e:
        result.is_up = False
        result.error = f'Connection refused'
    except Exception as e:
        result.is_up = False
        result.error = str(e)[:200]
    db.session.add(result)
    db.session.commit()
    from .alerting import evaluate
    evaluate(ep, result)
    return result


def check_all_due(app):
    with app.app_context():
        now = time.monotonic()
        eps = Endpoint.query.filter_by(is_active=True).all()
        for ep in eps:
            if (now - _last_checked.get(ep.id, 0)) >= ep.check_interval:
                try:
                    check_endpoint(ep)
                    _last_checked[ep.id] = now
                except Exception as e:
                    logger.error(f'Check failed {ep.name}: {e}')
        _prune(app)


def _prune(app):
    from flask import current_app
    cutoff = datetime.utcnow() - timedelta(days=current_app.config['HISTORY_DAYS'])
    n = CheckResult.query.filter(CheckResult.checked_at < cutoff).delete()
    if n:
        db.session.commit()


def uptime_history(endpoint_id, days=30):
    out = []
    for i in range(days - 1, -1, -1):
        d0 = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=i)
        d1 = d0 + timedelta(days=1)
        rows = CheckResult.query.filter(CheckResult.endpoint_id == endpoint_id,
                                        CheckResult.checked_at >= d0,
                                        CheckResult.checked_at < d1).all()
        total = len(rows)
        up = sum(1 for r in rows if r.is_up)
        avg_ms = round(sum(r.response_ms for r in rows if r.response_ms) /
                       max(1, sum(1 for r in rows if r.response_ms)), 1) if rows else None
        out.append({'date': d0.strftime('%Y-%m-%d'),
                    'uptime': round(up / total * 100, 1) if total else None,
                    'avg_ms': avg_ms, 'total': total})
    return out


def response_series(endpoint_id, hours=24):
    since = datetime.utcnow() - timedelta(hours=hours)
    rows = CheckResult.query.filter(CheckResult.endpoint_id == endpoint_id,
                                    CheckResult.checked_at >= since
                                    ).order_by(CheckResult.checked_at).all()
    return [{'t': r.checked_at.isoformat(), 'ms': r.response_ms, 'up': r.is_up} for r in rows]
