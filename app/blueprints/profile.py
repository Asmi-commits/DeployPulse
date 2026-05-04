import os
from flask import Blueprint, render_template, redirect, url_for, flash, current_app, request
from flask_login import login_required, current_user
from ..extensions import db
from ..models import Notification
from ..forms import ProfileForm, NotificationForm, ChangePasswordForm
from PIL import Image

profile_bp = Blueprint('profile', __name__)


def _save_avatar(file, username):
    ext = file.filename.rsplit('.', 1)[-1].lower()
    fname = f'{username}.{ext}'
    path = os.path.join(current_app.config['UPLOAD_FOLDER'], fname)
    img = Image.open(file)
    img = img.convert('RGB')
    img.thumbnail((200, 200))
    img.save(path)
    return fname


@profile_bp.route('/', methods=['GET', 'POST'])
@login_required
def index():
    pform = ProfileForm(obj=current_user)
    nform = NotificationForm(obj=current_user)
    pwform = ChangePasswordForm()

    tab = request.args.get('tab', 'profile')

    if tab == 'profile' and pform.validate_on_submit():
        current_user.display_name = pform.display_name.data or current_user.username
        current_user.bio = pform.bio.data
        current_user.timezone = pform.timezone.data
        if pform.avatar.data:
            try:
                current_user.avatar = _save_avatar(pform.avatar.data, current_user.username)
            except Exception:
                flash('Could not process image.', 'error')
        db.session.commit()
        flash('Profile updated.', 'success')
        return redirect(url_for('profile.index', tab='profile'))

    if tab == 'notifications' and nform.validate_on_submit():
        current_user.notif_email_down = nform.notif_email_down.data
        current_user.notif_email_up = nform.notif_email_up.data
        current_user.notif_email_slow = nform.notif_email_slow.data
        current_user.notif_email_weekly = nform.notif_email_weekly.data
        db.session.commit()
        flash('Notification preferences saved.', 'success')
        return redirect(url_for('profile.index', tab='notifications'))

    if tab == 'security' and pwform.validate_on_submit():
        if not current_user.check_password(pwform.current.data):
            flash('Current password is wrong.', 'error')
        else:
            current_user.set_password(pwform.new_password.data)
            db.session.commit()
            flash('Password changed.', 'success')
        return redirect(url_for('profile.index', tab='security'))

    return render_template('profile/index.html',
        pform=pform, nform=nform, pwform=pwform, tab=tab)


@profile_bp.route('/notifications/mark-read', methods=['POST'])
@login_required
def mark_read():
    current_user.notifications.filter_by(read=False).update({'read': True})
    db.session.commit()
    return '', 204


@profile_bp.route('/notifications/clear', methods=['POST'])
@login_required
def clear_notifications():
    current_user.notifications.delete()
    db.session.commit()
    flash('Notifications cleared.', 'info')
    return redirect(url_for('profile.index'))
