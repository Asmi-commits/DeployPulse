from flask import Blueprint, jsonify, request, abort
from flask_login import login_required, current_user
from ..models import Endpoint, CheckResult, AlertLog, Notification
from ..monitor import uptime_history, response_series, check_endpoint
from ..extensions import db

api_bp = Blueprint('api', __name__)


@api_bp.route('/status')
@login_required
def status():
    eps = current_user.endpoints.filter_by(is_active=True).all()
    return jsonify([e.to_dict() for e in eps])


@api_bp.route('/summary')
@login_required
def summary():
    eps = current_user.endpoints.all()
    up = sum(1 for e in eps if e.is_up is True)
    down = sum(1 for e in eps if e.is_up is False)
    return jsonify({
        'total': len(eps), 'up': up, 'down': down,
        'unknown': len(eps) - up - down,
        'uptime': round(sum(e.uptime_pct for e in eps) / max(1, len(eps)), 2)
    })


@api_bp.route('/endpoint/<int:eid>/history')
@login_required
def history(eid):
    ep = Endpoint.query.get_or_404(eid)
    if ep.user_id != current_user.id:
        abort(403)
    return jsonify(uptime_history(eid, int(request.args.get('days', 30))))


@api_bp.route('/endpoint/<int:eid>/series')
@login_required
def series(eid):
    ep = Endpoint.query.get_or_404(eid)
    if ep.user_id != current_user.id:
        abort(403)
    return jsonify(response_series(eid, int(request.args.get('hours', 24))))


@api_bp.route('/endpoint/<int:eid>/check', methods=['POST'])
@login_required
def manual_check(eid):
    ep = Endpoint.query.get_or_404(eid)
    if ep.user_id != current_user.id:
        abort(403)
    r = check_endpoint(ep)
    return jsonify({'is_up': r.is_up, 'ms': r.response_ms, 'code': r.status_code})


@api_bp.route('/notifications')
@login_required
def notifications():
    notifs = current_user.notifications.order_by(Notification.created_at.desc()).limit(20).all()
    return jsonify([n.to_dict() for n in notifs])


@api_bp.route('/notifications/<int:nid>/read', methods=['POST'])
@login_required
def read_notif(nid):
    n = Notification.query.get_or_404(nid)
    if n.user_id != current_user.id:
        abort(403)
    n.read = True
    db.session.commit()
    return jsonify({'ok': True})
