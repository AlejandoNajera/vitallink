from fastapi import FastAPI

from app.api.v1.router import api_router

app = FastAPI(
    title="VitalLink Backend API",
    version="0.1.0",
    description=(
        "API de telemetría biométrica (ESP32-WROOM, MAX30102, AHT20+BMP280) "
        "y detección adaptativa de hipoxia silenciosa por altitud."
    ),
)

app.include_router(api_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
