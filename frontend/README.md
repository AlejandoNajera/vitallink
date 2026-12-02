# VitalLink Frontend

Dashboard web para visualización de telemetría biométrica, estado de altitud y alertas de hipoxia silenciosa, junto con su suite de pruebas **QA E2E**.

## Responsabilidades

- Visualizar métricas de SpO2, frecuencia cardíaca, presión/altitud y alertas activas usando datos sintéticos en pruebas.
- Mantener pruebas E2E automatizadas que validen los flujos críticos del dashboard sin depender de servicios externos reales (Twilio mockeado).

## Validación

- Ningún cambio en `frontend/` se cierra sin la suite E2E y el build en verde.
