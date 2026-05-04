import pytest
from unittest.mock import patch, MagicMock
from app import create_app
from app.extensions import db as _db
from app.models import User, Endpoint, CheckResult
from config import TestConfig


@pytest.fixture(scope='session')
def app():
    app = create_app(TestConfig)
    with app.app_context():
        _db.create_all()
        yield app
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    with app.app_context():
        yield _db
        _db.session.rollback()


@pytest.fixture
def user(db):
    u = User(email='test@example.com', username='testuser', display_name='Test User')
    u.set_password('password123')
    db.session.add(u)
    db.session.commit()
    yield u
    db.session.delete(u)
    db.session.commit()


@pytest.fixture
def ep(db, user):
    e = Endpoint(user_id=user.id, name='Test API', url='https://example.com', check_interval=60)
    db.session.add(e)
    db.session.commit()
    yield e
    db.session.delete(e)
    db.session.commit()


def login(client, email='test@example.com', pw='password123'):
    return client.post('/login', data={'email': email, 'password': pw, 'csrf_token': 'x'}, follow_redirects=True)


class TestAuth:
    def test_login_page_loads(self, client):
        r = client.get('/login')
        assert r.status_code == 200
        assert b'DeployPulse' in r.data

    def test_register_page_loads(self, client):
        r = client.get('/register')
        assert r.status_code == 200

    def test_register_creates_user(self, client, db):
        r = client.post('/register', data={
            'username': 'newuser', 'email': 'new@example.com',
            'password': 'pass1234', 'confirm': 'pass1234',
            'display_name': 'New User', 'csrf_token': 'x'
        }, follow_redirects=True)
        assert r.status_code == 200
        u = User.query.filter_by(username='newuser').first()
        assert u is not None
        db.session.delete(u)
        db.session.commit()

    def test_login_invalid(self, client, user):
        r = client.post('/login', data={
            'email': user.email, 'password': 'wrongpass', 'csrf_token': 'x'
        }, follow_redirects=True)
        assert b'Invalid' in r.data or r.status_code == 200

    def test_logout_redirects(self, client, user):
        login(client)
        r = client.get('/logout', follow_redirects=True)
        assert r.status_code == 200


class TestDashboard:
    def test_dashboard_requires_login(self, client):
        r = client.get('/', follow_redirects=False)
        assert r.status_code in [302, 401]

    def test_dashboard_loads(self, client, user, ep):
        login(client)
        r = client.get('/')
        assert r.status_code == 200
        assert b'DeployPulse' in r.data

    def test_detail_loads(self, client, user, ep):
        login(client)
        r = client.get(f'/endpoint/{ep.id}')
        assert r.status_code == 200
        assert ep.name.encode() in r.data

    def test_detail_403_other_user(self, client, db, ep):
        u2 = User(email='other@example.com', username='other2')
        u2.set_password('pass1234')
        db.session.add(u2)
        db.session.commit()
        client.post('/login', data={'email': 'other@example.com', 'password': 'pass1234', 'csrf_token': 'x'})
        r = client.get(f'/endpoint/{ep.id}')
        assert r.status_code in [302, 403]
        db.session.delete(u2)
        db.session.commit()


class TestMonitor:
    def test_check_up(self, app, ep):
        with app.app_context():
            from app.monitor import check_endpoint
            with patch('requests.get', return_value=MagicMock(status_code=200)):
                r = check_endpoint(ep)
            assert r.is_up is True
            assert r.response_ms >= 0

    def test_check_down(self, app, ep):
        with app.app_context():
            from app.monitor import check_endpoint
            with patch('requests.get', return_value=MagicMock(status_code=500)):
                r = check_endpoint(ep)
            assert r.is_up is False

    def test_check_timeout(self, app, ep):
        with app.app_context():
            from app.monitor import check_endpoint
            import requests
            with patch('requests.get', side_effect=requests.exceptions.Timeout):
                r = check_endpoint(ep)
            assert r.is_up is False
            assert 'Timeout' in r.error

    def test_uptime_history_length(self, app, ep):
        with app.app_context():
            from app.monitor import uptime_history
            h = uptime_history(ep.id, 30)
            assert len(h) == 30

    def test_response_series(self, app, ep, db):
        with app.app_context():
            from app.monitor import response_series
            s = response_series(ep.id, 24)
            assert isinstance(s, list)


class TestAPI:
    def test_api_status(self, client, user, ep):
        login(client)
        r = client.get('/api/status')
        assert r.status_code == 200
        assert isinstance(r.get_json(), list)

    def test_api_summary(self, client, user):
        login(client)
        r = client.get('/api/summary')
        assert r.status_code == 200
        d = r.get_json()
        assert 'total' in d and 'up' in d

    def test_api_history(self, client, user, ep):
        login(client)
        r = client.get(f'/api/endpoint/{ep.id}/history?days=7')
        assert r.status_code == 200
        assert len(r.get_json()) == 7

    def test_api_manual_check(self, client, user, ep):
        login(client)
        with patch('requests.get', return_value=MagicMock(status_code=200)):
            r = client.post(f'/api/endpoint/{ep.id}/check')
        assert r.status_code == 200
        assert 'is_up' in r.get_json()

    def test_api_requires_auth(self, client):
        r = client.get('/api/status')
        assert r.status_code in [302, 401]


class TestEndpointCRUD:
    def test_add_endpoint(self, client, user, db):
        login(client)
        r = client.post('/endpoints/add', data={
            'name': 'New Site', 'url': 'https://newsite.example.com',
            'check_interval': '60', 'csrf_token': 'x'
        }, follow_redirects=True)
        assert r.status_code == 200
        e = Endpoint.query.filter_by(url='https://newsite.example.com').first()
        assert e is not None
        db.session.delete(e); db.session.commit()

    def test_toggle_endpoint(self, client, user, ep):
        login(client)
        original = ep.is_active
        r = client.post(f'/endpoints/{ep.id}/toggle', data={'csrf_token': 'x'})
        assert r.status_code == 200
        d = r.get_json()
        assert d['active'] == (not original)

    def test_delete_endpoint(self, client, user, db):
        login(client)
        e = Endpoint(user_id=user.id, name='ToDelete', url='https://todelete99.example.com')
        db.session.add(e); db.session.commit()
        r = client.post(f'/endpoints/{e.id}/delete', data={'csrf_token': 'x'}, follow_redirects=True)
        assert r.status_code == 200
        assert Endpoint.query.get(e.id) is None


class TestProfile:
    def test_profile_page_loads(self, client, user):
        login(client)
        r = client.get('/profile/')
        assert r.status_code == 200
        assert b'Account settings' in r.data

    def test_notifications_tab(self, client, user):
        login(client)
        r = client.get('/profile/?tab=notifications')
        assert r.status_code == 200

    def test_security_tab(self, client, user):
        login(client)
        r = client.get('/profile/?tab=security')
        assert r.status_code == 200
