from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.main import app
from app.models import Base
from app.services.admin_auth import AuthService, get_auth_service
from helpers import FakeClock, FakeTelegram


@pytest.fixture
def test_settings(tmp_path) -> Settings:
    return Settings(
        _env_file=None,
        app_env="test",
        database_url="sqlite://",
        cors_origins="http://localhost:3000",
        media_root=str(tmp_path / "media"),
        media_public_base_url="http://testserver",
        telegram_bot_token="test-bot-token-secret-xyz",
        telegram_admin_username="admin",
        telegram_admin_chat_id="123456789",
        auth_code_ttl_seconds=30,
        auth_max_attempts=5,
        auth_resend_cooldown_seconds=10,
        auth_send_window_seconds=600,
        auth_max_sends_per_window=10,
        auth_session_ttl_seconds=3600,
        auth_cookie_secure=False,
        auth_cookie_samesite="lax",
    )


@pytest.fixture
def env(test_settings: Settings):
    clock = FakeClock()
    telegram = FakeTelegram()
    service = AuthService(test_settings, telegram, clock=clock)

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_session = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db():
        with test_session() as session:
            yield session

    app.dependency_overrides[get_auth_service] = lambda: service
    app.dependency_overrides[get_settings] = lambda: test_settings
    app.dependency_overrides[get_db] = override_get_db

    client = TestClient(app)
    second_client = TestClient(app)

    yield SimpleNamespace(
        client=client,
        second_client=second_client,
        service=service,
        telegram=telegram,
        clock=clock,
        settings=test_settings,
        engine=engine,
        session_factory=test_session,
    )

    client.close()
    second_client.close()
    app.dependency_overrides.clear()
    engine.dispose()
