#pragma once

#include <Arduino.h>

namespace vitallink {

// Alineado 1:1 con TelemetryIn de backend/app/schemas/telemetry.py
struct TelemetryPacket {
    float spo2 = 0.0f;
    int heart_rate = 0;
    float pressure_hpa = 0.0f;
    float temperature_c = 0.0f;
    float humidity_pct = 0.0f;
    float battery_pct = 0.0f;
    float estimated_altitude_m = 0.0f;
    char timestamp_iso[25] = {0};  // "YYYY-MM-DDTHH:MM:SSZ"
    bool has_timestamp = false;
    bool valid_vitals = false;
    bool finger_detected = false;
};

struct SensorHealth {
    bool max30102_ok = false;
    bool aht20_ok = false;
    bool bmp280_ok = false;
};

}  // namespace vitallink
