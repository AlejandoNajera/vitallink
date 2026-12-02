# VitalLink Firmware

Firmware embebido en C++ desarrollado con **PlatformIO** para el nodo wearable **ESP32-WROOM**.

## Hardware Oficial

- **Microcontrolador**: ESP32-WROOM
- **Oximetría y frecuencia cardíaca**: MAX30102 (SpO2 / FC)
- **Ambiente y presión barométrica**: Módulo combinado AHT20 + BMP280 (*estrictamente prohibido usar librerías de BME280*)
- **Pantalla**: OLED SSD1306 (interfaz I2C)
- **Energía**: Cargador TP4056 + batería LiPo 2000mAh

## Validación

- Compilar y verificar con `pio run` antes de cerrar cualquier tarea de firmware.
