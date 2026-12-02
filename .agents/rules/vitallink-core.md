---
trigger: always_on
description: Reglas inviolables de hardware, seguridad, privacidad, Git y calidad para el monorepo VitalLink.
---

# Reglas Inviolables de VitalLink (`vitallink-core`)

Estas reglas aplican de forma obligatoria en todo el monorepo VitalLink. Ningún agente ni desarrollador puede omitirlas.

## 1. Hardware Oficial

El firmware y cualquier modelo de telemetría deben ajustarse estrictamente a la lista de hardware oficial:

- **Microcontrolador**: `ESP32-WROOM` (desarrollo en C++ con PlatformIO).
- **Sensor de oximetría y pulso**: `MAX30102` (SpO2 y frecuencia cardíaca).
- **Sensor ambiental y barométrico**: módulo combinado `AHT20+BMP280`.
  - **PROHIBIDO** usar librerías de `BME280` (p. ej. `Adafruit_BME280` o equivalentes); utilizar exclusivamente librerías dedicadas para `AHT20` y `BMP280`.
- **Pantalla**: `OLED SSD1306` por bus `I2C`.
- **Gestión de energía**: cargador `TP4056` y batería `LiPo 2000mAh`.

## 2. Seguridad y Privacidad

- **Cero secretos en el repositorio**: Nunca hardcodear tokens de Twilio (`TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`), contraseñas, claves API ni cadenas de conexión con credenciales reales en el código, tests o historial de Git.
- **Variables de entorno**: Documentar siempre todas las variables requeridas en `.env.example` con valores ficticios y cargar los secretos reales únicamente desde `.env` (ignorado por Git) o el gestor de secretos del entorno.
- **Twilio siempre mockeado en pruebas**: En tests unitarios, de integración, de altitud y E2E se debe mockear siempre el cliente/envío de Twilio. Nunca disparar SMS/llamadas reales desde pruebas automatizadas.
- **Privacidad de datos**: Está estrictamente **prohibido** usar, almacenar o commitear datos reales de pacientes. Utilizar exclusivamente **datasets sintéticos** en desarrollo, pruebas, logs y reportes.

## 3. Git y Calidad

- **Protección de `main`**: Nunca programar ni hacer commits de desarrollo directamente sobre `main`. Crear siempre una rama dedicada con prefijo `feat/<descripcion>` o `fix/<descripcion>`.
- **Puerta de calidad obligatoria**: Ninguna tarea se considera cerrada sin sus pruebas correspondientes en verde:
  - Backend / Ops: `pytest` en verde.
  - Firmware: compilación limpia con `pio run`.
  - Frontend: suite de QA E2E (y build) en verde.
