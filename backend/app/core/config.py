from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = "development"
    log_level: str = "INFO"
    cors_allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]

    database_url: str = (
        "postgresql+psycopg://vitallink:change_me_local_only@localhost:5432/vitallink_db"
    )
    test_database_url: str = "sqlite+pysqlite:///:memory:"

    # Twilio WhatsApp (siempre mockeado en pruebas)
    twilio_mock: bool = True
    twilio_account_sid: str = "AC_REPLACE_ME"
    twilio_auth_token: str = "REPLACE_ME"
    twilio_whatsapp_from: str = "whatsapp:+14155238886"
    twilio_whatsapp_to: str = "whatsapp:+51900000000"

    # Parámetros del algoritmo adaptativo por presión BMP280 e histéresis MAX30102
    barometric_sea_level_hpa: float = 1013.25
    hypoxia_min_consecutive_readings: int = 3
    hypoxia_persistence_window_seconds: float = 55.0
    hypoxia_hysteresis_pct: float = 2.0
    alert_cooldown_seconds: float = 300.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
