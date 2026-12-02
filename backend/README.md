# VitalLink Backend

Servicio backend encargado de la ingesta de telemetría biométrica, el algoritmo adaptativo de detección de hipoxia silenciosa según altitud (presión BMP280) y la gestión de alertas.

## Stack

- **API**: FastAPI (Python)
- **Base de datos y migraciones**: PostgreSQL + SQLAlchemy + Alembic
- **Infraestructura local**: Docker Compose
- **Pruebas**: `pytest` (exclusivamente con datasets sintéticos y Twilio mockeado)

## Reglas clave

- Nunca hardcodear credenciales ni tokens de Twilio; cargar variables desde `.env` (referencia en `../.env.example`).
- Toda funcionalidad o corrección debe pasar `pytest` en verde antes de cerrar la tarea.
