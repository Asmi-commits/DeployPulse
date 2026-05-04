from flask import Blueprint, request, redirect, url_for, flash, jsonify, render_template, abort
from flask_login import login_required, current_user
from ..extensions import db
from ..models import Endpoint
from ..forms import EndpointForm

ep_bp = Blueprint('endpoints', __name__)


@ep_bp.route('/add', methods=['POST'])
@login_required
def add():
    form = EndpointForm()
    if form.validate_on_submit():
        url = form.url.data.strip()
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        if Endpoint.query.filter_by(user_id=current_user.id, url=url).first():
            flash('You are already monitoring that URL.', 'warning')
            return redirect(url_for('dash.index'))
        ep = Endpoint(user_id=current_user.id, name=form.name.data.strip(),
                      url=url, check_interval=form.check_interval.data,
                      tag=form.tag.data or None,
                      expected_status=form.expected_status.data or 200)
        db.session.add(ep)
        db.session.commit()
        flash(f'Now monitoring {ep.name}.', 'success')
    else:
        flash('Check your input.', 'error')
    return redirect(url_for('dash.index'))


@ep_bp.route('/<int:eid>/toggle', methods=['POST'])
@login_required
def toggle(eid):
    ep = Endpoint.query.get_or_404(eid)
    if ep.user_id != current_user.id:
        abort(403)
    ep.is_active = not ep.is_active
    db.session.commit()
    return jsonify({'active': ep.is_active})


@ep_bp.route('/<int:eid>/delete', methods=['POST'])
@login_required
def delete(eid):
    ep = Endpoint.query.get_or_404(eid)
    if ep.user_id != current_user.id:
        abort(403)
    name = ep.name
    db.session.delete(ep)
    db.session.commit()
    flash(f'Removed {name}.', 'info')
    return redirect(url_for('dash.index'))
