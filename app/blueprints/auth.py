from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from ..extensions import db
from ..models import User, Endpoint
from ..forms import LoginForm, RegisterForm

auth_bp = Blueprint('auth', __name__)

DEMO_ENDPOINTS = [
    ('GitHub', 'https://github.com', 60),
    ('Google', 'https://www.google.com', 60),
    ('Hacker News', 'https://news.ycombinator.com', 120),
    ('JSONPlaceholder', 'https://jsonplaceholder.typicode.com/posts/1', 60),
]


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dash.index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            user.last_seen = __import__('datetime').datetime.utcnow()
            db.session.commit()
            nxt = request.args.get('next')
            return redirect(nxt or url_for('dash.index'))
        flash('Invalid email or password.', 'error')
    return render_template('auth/login.html', form=form)


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dash.index'))
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data.lower()).first():
            flash('Email already registered.', 'error')
            return render_template('auth/register.html', form=form)
        if User.query.filter_by(username=form.username.data).first():
            flash('Username taken.', 'error')
            return render_template('auth/register.html', form=form)
        user = User(
            email=form.email.data.lower().strip(),
            username=form.username.data.strip(),
            display_name=form.display_name.data or form.username.data,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()
        for name, url, interval in DEMO_ENDPOINTS:
            db.session.add(Endpoint(user_id=user.id, name=name, url=url, check_interval=interval))
        db.session.commit()
        login_user(user)
        flash(f'Welcome, {user.display_name}! Your account is ready.', 'success')
        return redirect(url_for('dash.index'))
    return render_template('auth/register.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))
