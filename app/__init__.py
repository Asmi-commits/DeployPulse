import os
from flask import Flask
from .extensions import db, login_manager, bcrypt, scheduler, mail, csrf
from config import Config


def create_app(config=Config):
    app = Flask(__name__)
    app.config.from_object(config)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    bcrypt.init_app(app)
    mail.init_app(app)
    csrf.init_app(app)
    scheduler.init_app(app)

    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please sign in to continue.'
    login_manager.login_message_category = 'info'

    from .blueprints.auth import auth_bp
    from .blueprints.dashboard import dash_bp
    from .blueprints.endpoints import ep_bp
    from .blueprints.profile import profile_bp
    from .blueprints.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dash_bp)
    app.register_blueprint(ep_bp, url_prefix='/endpoints')
    app.register_blueprint(profile_bp, url_prefix='/profile')
    app.register_blueprint(api_bp, url_prefix='/api')

    with app.app_context():
        db.create_all()
        from .scheduler import register_jobs
        from .extensions import scheduler as _scheduler
        register_jobs(app)
        if not _scheduler.running:
            _scheduler.start()

    return app
