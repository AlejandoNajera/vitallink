# VitalLink

Monorepo del sistema de monitoreo biométrico y detección adaptativa de hipoxia silenciosa en altura **VitalLink**.

## Estructura del Monorepo

| Carpeta | Descripción |
| :--- | :--- |
| `backend/` | API REST y lógica de alertas en FastAPI + PostgreSQL + SQLAlchemy/Alembic + Docker Compose + `pytest`. |
| `firmware/` | Firmware en C++ con PlatformIO para `ESP32-WROOM` (MAX30102, AHT20+BMP280, OLED SSD1306, TP4056, LiPo 2000mAh). |
| `frontend/` | Dashboard web de monitoreo y suite de pruebas QA E2E. |
| `ops_agents/` | Scripts en Python para análisis de logs de prueba, auditoría de dependencias y generación de reportes. |
| `reports/` | Reportes periódicos generados (p. ej. `auditoria_YYYY-MM-DD.md`). |
| `.agents/` | Reglas inviolables del proyecto y workflows operativos. |

## Reglas y Flujo de Trabajo

- Consulta [.agents/rules/vitallink-core.md](.agents/rules/vitallink-core.md) antes de realizar cambios.
- Crea siempre ramas `feat/<nombre>` o `fix/<nombre>` a partir de `main`; nunca trabajes directamente sobre `main`.
- Copia `.env.example` a `.env` para configuración local y nunca commitees secretos ni datos reales de pacientes.
