---
description: Validar el algoritmo adaptativo de hipoxia silenciosa con datasets sintéticos a 150 m, 2500 m, 3400 m y 4300 m s. n. m. (presión BMP280) y alerta mockeada en < 60 s sin falsos positivos.
---

# Workflow: Validación de Algoritmo Adaptativo por Altitud (`test-altitud`)

## Objetivo

Verificar que el algoritmo adaptativo de detección de **hipoxia silenciosa** de VitalLink ajusta correctamente los umbrales de SpO2 según la altitud derivada de la presión barométrica del sensor **BMP280**, dispara alertas (con **Twilio mockeado**) en **menos de 60 segundos** ante eventos hipóxicos reales y mantiene **cero falsos positivos** en escenarios de aclimatación normal.

## Restricciones Obligatorias

- Usar **únicamente datasets sintéticos** (prohibido usar datos reales de pacientes).
- Mantener **Twilio siempre mockeado** (`TWILIO_MOCK=true` / mock de cliente en `pytest`).
- Referenciar únicamente lecturas del sensor barométrico **BMP280** (nunca BME280).

## Escenarios de Altitud Requeridos

Evaluar el algoritmo frente a datasets sintéticos que cubran tanto **estado basal/aclimatado normal** (sin alerta) como **episodio de hipoxia silenciosa** (alerta obligatoria < 60 s) en cada uno de los cuatro pisos altitudinales:

| Altitud (m s. n. m.) | Presión BMP280 aprox. (hPa) | Caso Normal (esperado) | Caso Hipoxia Silenciosa (esperado) |
| :--- | :--- | :--- | :--- |
| **150 m** | ~995 hPa | Sin alerta (0 falsos positivos) | Alerta mockeada en < 60 s |
| **2500 m** | ~747 hPa | Sin alerta (0 falsos positivos) | Alerta mockeada en < 60 s |
| **3400 m** | ~666 hPa | Sin alerta (0 falsos positivos) | Alerta mockeada en < 60 s |
| **4300 m** | ~593 hPa | Sin alerta (0 falsos positivos) | Alerta mockeada en < 60 s |

## Pasos de Ejecución

1. **Verificar rama y entorno**:
   - Confirmar que no se está trabajando directamente en `main` (usar rama `feat/` o `fix/` si se requieren cambios).
   - Confirmar que `.env` / variables de entorno de prueba tienen `TWILIO_MOCK=true`.
2. **Preparar o verificar datasets sintéticos**:
   - Comprobar que existen fixtures/datasets sintéticos para **150 m, 2500 m, 3400 m y 4300 m s. n. m.** con presión BMP280, SpO2 y frecuencia cardíaca (MAX30102) simulados.
3. **Ejecutar la suite de pruebas de altitud**:
   - Ejecutar `pytest` sobre las pruebas del algoritmo adaptativo y del despachador de alertas mockeado en `backend/`.
4. **Validar criterios de aceptación**:
   - Todos los casos de hipoxia silenciosa en las 4 altitudes generan la alerta mockeada con latencia **< 60 s**.
   - Todos los casos basales/aclimatados en las 4 altitudes producen **0 falsos positivos**.
   - El mock de Twilio registra el payload esperado sin realizar llamadas de red reales.
5. **Reportar resultados**:
   - Resumir el resultado por cada altitud (tiempo de detección, tasa de falsos positivos y estado de `pytest`). No cerrar la tarea si algún test falla.
