"""Auth, RBAC, lockout, and admin break-glass audit log tests."""
from app.core.constants import DISCLAIMER
from app.db.models import AuditLog


def _login(client, email: str, password: str):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def test_user_cannot_access_admin_endpoints(client, seeded_users):
    res = _login(client, "alice@example.com", "TestPass123")
    assert res.status_code == 200
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    admin_res = client.get("/api/v1/admin/stats", headers=headers)
    assert admin_res.status_code == 403


def test_admin_can_view_stats_with_disclaimer(client, seeded_users):
    res = _login(client, "admin@example.com", "AdminPass123")
    assert res.status_code == 200
    headers = {"Authorization": f"Bearer {res.json()['access_token']}"}
    stats = client.get("/api/v1/admin/stats", headers=headers)
    assert stats.status_code == 200
    assert stats.json()["disclaimer"] == DISCLAIMER


def test_account_locks_after_repeated_failed_logins(client, seeded_users):
    for _ in range(5):
        r = _login(client, "bob@example.com", "WrongPassword1")
        assert r.status_code == 401
    locked = _login(client, "bob@example.com", "TestPass123")
    assert locked.status_code == 423


def test_audit_log_records_login(client, db_session, seeded_users):
    _login(client, "alice@example.com", "TestPass123")
    entry = db_session.query(AuditLog).filter(AuditLog.action == "USER_LOGIN").first()
    assert entry is not None
