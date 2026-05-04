import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-change-in-prod-32chars!!')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', f'sqlite:///{os.path.join(BASE_DIR, "deploypulse.db")}')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True
    PERMANENT_SESSION_LIFETIME = timedelta(days=30)

    # Scheduler
    SCHEDULER_API_ENABLED = False
    SCHEDULER_TIMEZONE = 'UTC'

    # Monitor
    CHECK_TIMEOUT = int(os.environ.get('CHECK_TIMEOUT', '10'))
    HISTORY_DAYS = int(os.environ.get('HISTORY_DAYS', '30'))
    SLOW_MS = int(os.environ.get('SLOW_MS', '2000'))
    ALERT_COOLDOWN = int(os.environ.get('ALERT_COOLDOWN', '15'))

    # Mail
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', '587'))
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', '')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', '')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', 'noreply@deploypulse.io')

    # Upload
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'app', 'static', 'avatars')
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2MB

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
    SCHEDULER_API_ENABLED = False
    LOGIN_DISABLED = False
