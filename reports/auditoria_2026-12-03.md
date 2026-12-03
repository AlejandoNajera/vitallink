# Reporte de Auditoría Semanal — VitalLink (2026-12-03)

## 1. Resumen Ejecutivo

- **Fecha de ejecución (UTC)**: `2026-12-03T00:48:54Z`
- **Estado global**: `WARN`
- **Dispositivos sintéticos analizados**: `4` (17 eventos)
- **Latencia promedio de alerta Twilio (mock)**: `30.00 s` (objetivo `< 60 s`, sobre umbral: `0`)
- **Falsos positivos detectados**: `0`
- **Picos anómalos MAX30102 filtrados**: `1`
- **Auditoría de dependencias**: Backend=`OUTDATED`, Frontend=`VULNERABLE`

## 2. Análisis de Logs de Telemetría Sintética

Fuente analizada: `C:\Users\Usuario\AppData\Local\Temp\vitallink_ops_3e5o5kbo\synthetic_telemetry.jsonl`

| Dispositivo | Muestras | Pérdida de paquetes (%) | Desconexiones | Picos MAX30102 | Falsos Positivos | Latencia Prom. Alerta (s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `esp32-vl-150m` | 5 | 0.0% | 0 | 1 | 0 | N/A |
| `esp32-vl-2500m` | 4 | 0.0% | 0 | 0 | 0 | N/A |
| `esp32-vl-3400m` | 4 | 33.3% | 1 | 0 | 0 | N/A |
| `esp32-vl-4300m` | 4 | 0.0% | 0 | 0 | 0 | 30.00 |

## 3. Auditoría de Dependencias Desactualizadas

### backend (Python) — Estado: `OUTDATED`

| Paquete | Versión Actual | Última Versión |
| :--- | :--- | :--- |
| `pytest` | `8.4.2` | `9.2.0` |

### frontend (Node.js) — Estado: `VULNERABLE`
- **Vulnerabilidades reportadas**: moderate: **1**, critical: **2**

| Paquete | Versión Actual | Última Versión |
| :--- | :--- | :--- |
| `@testing-library/jest-dom` | `6.9.1` | `8.0.0` |
| `@vitejs/plugin-react` | `4.7.0` | `6.3.1` |
| `jsdom` | `26.1.0` | `31.0.1` |
| `typescript` | `5.9.3` | `7.0.2` |
| `vite` | `6.4.6` | `8.4.1` |
| `vitest` | `3.2.7` | `5.1.2` |

### firmware (`firmware/platformio.ini`)
- `sparkfun/SparkFun MAX3010x Pulse and Proximity Sensor Library@1.1.2`
- `adafruit/Adafruit AHTX0@2.0.5`
- `adafruit/Adafruit BMP280 Library@2.6.8`
- `adafruit/Adafruit SSD1306@2.5.13`
- `adafruit/Adafruit GFX Library@1.11.11`
- `bblanchon/ArduinoJson@7.2.1`

## 4. Cumplimiento de Reglas (`vitallink-core`) y Seguridad

- [x] Sin librerías `BME280` en `firmware/` (módulo oficial `AHT20+BMP280`).
- [x] `.gitignore` protege `.env`, `*.log` y `firmware/include/secrets.h`.
- [x] Sin secretos ni datos reales de pacientes detectados en logs sintéticos.

## 5. Acciones Recomendadas

- Revisar estabilidad Wi-Fi y drenaje del buffer circular offline en nodos con > 5% de pérdida.
- Evaluar actualización controlada de dependencias en `frontend/` (`npm audit`) en rama `fix/`.
- Planificar actualización de paquetes desactualizados validando `pytest` y Playwright E2E.
