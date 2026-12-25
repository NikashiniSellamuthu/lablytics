"""Shared pytest fixtures using an isolated SQLite database and temp encrypted storage."""
from pathlib import Path
import tempfile

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.constants import RoleName
from app.core.deps import get_db
from app.core.rate_limit import rate_limiter
from app.core.security import hash_password
from app.db.base import Base
from app.db.models import CanonicalTest, ReportType, Role, SystemSetting, User
from app.main import app


@pytest.fixture()
def tmp_storage(monkeypatch):
    with tempfile.TemporaryDirectory() as d:
        monkeypatch.setenv("UPLOAD_STORAGE_DIR", d)
        from app.core.config import get_settings

        get_settings.cache_clear()
        yield Path(d)
        get_settings.cache_clear()


@pytest.fixture()
def db_session(tmp_storage, monkeypatch):
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    # Ensure background/sync OCR tasks share the exact same in-memory test database.
    import app.services.tasks as tasks_mod

    monkeypatch.setattr(tasks_mod, "SessionLocal", TestingSessionLocal)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()

    # Seed roles & baseline canonical tests
    user_role = Role(name=RoleName.USER.value, description="User")
    admin_role = Role(name=RoleName.ADMIN.value, description="Admin")
    session.add_all([user_role, admin_role])
    session.flush()

    cbc = ReportType(code="CBC", display_name="Complete Blood Count", parser_version="1.0.0")
    generic = ReportType(code="GENERIC", display_name="Generic", parser_version="1.0.0")
    session.add_all([cbc, generic])
    session.flush()

    session.add(
        CanonicalTest(
            report_type_id=cbc.id,
            canonical_name="hemoglobin",
            display_name="Hemoglobin",
            default_unit="g/dL",
        )
    )
    session.add(
        CanonicalTest(
            report_type_id=cbc.id,
            canonical_name="platelet_count",
            display_name="Platelet Count",
            default_unit="/uL",
        )
    )
    session.add(
        SystemSetting(key="trend_stability_threshold_pct", value=5.0, description="Stability %")
    )
    session.add(
        SystemSetting(key="min_outlier_samples", value=5, description="Min samples")
    )
    session.commit()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def client(db_session):
    rate_limiter.reset()

    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def seeded_users(db_session):
    user_role = db_session.query(Role).filter(Role.name == RoleName.USER.value).first()
    admin_role = db_session.query(Role).filter(Role.name == RoleName.ADMIN.value).first()
    u1 = User(
        email="alice@example.com",
        password_hash=hash_password("TestPass123"),
        full_name="Alice Synthetic",
        role_id=user_role.id,
        is_active=True,
    )
    u2 = User(
        email="bob@example.com",
        password_hash=hash_password("TestPass123"),
        full_name="Bob Synthetic",
        role_id=user_role.id,
        is_active=True,
    )
    adm = User(
        email="admin@example.com",
        password_hash=hash_password("AdminPass123"),
        full_name="Admin Synthetic",
        role_id=admin_role.id,
        is_active=True,
    )
    db_session.add_all([u1, u2, adm])
    db_session.commit()
    return {"user1": u1, "user2": u2, "admin": adm}
