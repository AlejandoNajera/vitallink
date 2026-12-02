---
description: Analizar logs de telemetría de prueba, auditar dependencias desactualizadas y generar un reporte en reports/auditoria_YYYY-MM-DD.md.
---

# Workflow: Auditoría Semanal (`auditoria-semanal`)

## Objetivo

Ejecutar la revisión periódica del monorepo VitalLink para detectar anomalías en logs de telemetría sintética, identificar dependencias desactualizadas o vulnerables y dejar trazabilidad en `reports/auditoria_YYYY-MM-DD.md`.

## Restricciones Obligatorias

- Analizar únicamente **logs de telemetría de prueba (sintéticos)**; si se detecta cualquier indicio de datos reales de pacientes o secretos en logs/repositorio, reportarlo como hallazgo crítico de inmediato.
- Nunca exponer tokens, contraseñas ni contenido de archivos `.env` en el reporte generado.

## Pasos de Ejecución

1. **Análisis de logs de telemetría de prueba**:
   - Ejecutar los scripts correspondientes en `ops_agents/` (o inspeccionar los logs de prueba disponibles) para evaluar:
     - Errores de ingesta, timeouts o desconexiones simuladas de sensores (`MAX30102`, `AHT20+BMP280`, `SSD1306`).
     - Latencias de detección/alerta de hipoxia silenciosa que superen el umbral de **60 s**.
     - Eventos de falsos positivos o inconsistencias de presión BMP280.
2. **Auditoría de dependencias desactualizadas**:
   - Revisar los manifiestos presentes en el monorepo:
     - `backend/` y `ops_agents/` (Python: `pip list --outdated` / `pyproject.toml` / `requirements*.txt`).
     - `frontend/` (Node.js: `npm outdated` / `package.json`).
     - `firmware/` (PlatformIO: librerías en `platformio.ini`, verificando además que **no** exista ninguna dependencia de `BME280`).
3. **Verificación de higiene y reglas del repositorio**:
   - Comprobar que `.gitignore` bloquea `.env`, logs y binarios temporales.
   - Confirmar cumplimiento de `.agents/rules/vitallink-core.md`.
4. **Generar reporte semanal**:
   - Crear el archivo `reports/auditoria_YYYY-MM-DD.md` (usando la fecha actual en formato ISO `YYYY-MM-DD`) con las secciones:
     1. **Resumen Ejecutivo**
     2. **Análisis de Logs de Telemetría Sintética**
     3. **Auditoría de Dependencias Desactualizadas**
     4. **Cumplimiento de Reglas (`vitallink-core`) y Seguridad**
     5. **Acciones Recomendadas**
5. **Validación**:
   - Verificar que el reporte se creó correctamente en `reports/auditoria_YYYY-MM-DD.md` y que los scripts/tests de `ops_agents/` pasan con `pytest` (si aplica).
