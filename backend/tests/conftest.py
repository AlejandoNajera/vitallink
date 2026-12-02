from collections.abc import Generator
import os

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.core.database import Base, get_db
from app.main import app
from app.services.notifier import MockTwilioWhatsAppNotifier, get_notifier


@pytest.fixture()
def test_settings() -> Settings:
    return Settings(
        environment="test",
        database_url=os.getenv("TEST_DATABASE_URL", "sqlite+pysqlite:///:memory:"),
        twilio_mock=True,
        twilio_whatsapp_from="whatsapp:+14155238886",
        twilio_whatsapp_to="whatsapp:+51900000000",
        barometric_sea_level_hpa=1013.25,
        hypoxia_min_consecutive_readings=3,
        hypoxia_persistence_window_seconds=55.0,
        hypoxia_hysteresis_pct=2.0,
        alert_cooldown_seconds=300.0,
    )


@pytest.fixture()
def db_session(test_settings: Settings) -> Generator[Session, None, None]:
    url = test_settings.database_url
    if url.startswith("sqlite"):
        engine = create_engine(
            url,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    else:
        engine = create_engine(url, pool_pre_ping=True)

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(
        bind=engine, autocommit=False, autoflush=False, expire_on_commit=False
    )

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def mock_notifier() -> MockTwilioWhatsAppNotifier:
    return MockTwilioWhatsAppNotifier(default_recipient="whatsapp:+51900000000")


@pytest.fixture()
def client(
    db_session: Session,
    mock_notifier: MockTwilioWhatsAppNotifier,
    test_settings: Settings,
) -> Generator[TestClient, None, None]:
    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_notifier] = lambda: mock_notifier
    app.dependency_overrides[get_settings] = lambda: test_settings

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
