#include "sensors.h"

#include <Wire.h>
#include <cmath>
#include <spo2_algorithm.h>

namespace vitallink {

bool SensorManager::begin() {
    Wire.begin(kI2cSdaPin, kI2cSclPin);
    Wire.setClock(kI2cClockHz);

    analogReadResolution(12);
    analogSetPinAttenuation(kBatteryAdcPin, ADC_11db);

    // 1. MAX30102 (0x57)
    if (max30102_.begin(Wire, I2C_SPEED_STANDARD, kMax30102I2cAddr)) {
        const byte led_brightness = 60;
        const byte sample_average = 4;
        const byte led_mode = 2;       // Red + IR para SpO2
        const int sample_rate = 100;   // 100 Hz
        const int pulse_width = 411;   // 18-bit ADC
        const int adc_range = 4096;
        max30102_.setup(led_brightness, sample_average, led_mode, sample_rate, pulse_width,
                        adc_range);
        health_.max30102_ok = true;
    } else {
        health_.max30102_ok = false;
        Serial.println("[sensors] WARN: MAX30102 no detectado en 0x57");
    }

    // 2. AHT20 (0x38) - módulo combinado AHT20+BMP280
    if (aht20_.begin(&Wire, 0, kAht20I2cAddr)) {
        health_.aht20_ok = true;
    } else {
        health_.aht20_ok = false;
        Serial.println("[sensors] WARN: AHT20 no detectado en 0x38");
    }

    // 3. BMP280 (0x77 con fallback 0x76) - librería dedicada BMP280 (prohibido BME280)
    if (bmp280_.begin(kBmp280PrimaryAddr) || bmp280_.begin(kBmp280SecondaryAddr)) {
        bmp280_.setSampling(Adafruit_BMP280::MODE_NORMAL,
                            Adafruit_BMP280::SAMPLING_X2,
                            Adafruit_BMP280::SAMPLING_X16,
                            Adafruit_BMP280::FILTER_X16,
                            Adafruit_BMP280::STANDBY_MS_500);
        health_.bmp280_ok = true;
    } else {
        health_.bmp280_ok = false;
        Serial.println("[sensors] WARN: BMP280 no detectado en 0x77/0x76");
    }

    return health_.max30102_ok && health_.aht20_ok && health_.bmp280_ok;
}

void SensorManager::pollMax30102() {
    if (!health_.max30102_ok) {
        return;
    }

    max30102_.check();
    while (max30102_.available()) {
        const uint32_t red = max30102_.getFIFORed();
        const uint32_t ir = max30102_.getFIFOIR();
        max30102_.nextSample();

        finger_detected_ = (ir >= kMax30102FingerThreshold);
        if (!finger_detected_) {
            sample_index_ = 0;
            latest_vitals_valid_ = false;
            continue;
        }

        red_buffer_[sample_index_] = red;
        ir_buffer_[sample_index_] = ir;
        sample_index_++;

        if (sample_index_ >= kMax30102SampleBufferSize) {
            int32_t spo2_val = 0;
            int8_t spo2_valid = 0;
            int32_t hr_val = 0;
            int8_t hr_valid = 0;

            maxim_heart_rate_and_oxygen_saturation(ir_buffer_,
                                                   kMax30102SampleBufferSize,
                                                   red_buffer_,
                                                   &spo2_val,
                                                   &spo2_valid,
                                                   &hr_val,
                                                   &hr_valid);

            if (spo2_valid == 1 && hr_valid == 1 && spo2_val >= 50 && spo2_val <= 100 &&
                hr_val >= 25 && hr_val <= 240) {
                latest_spo2_ = static_cast<float>(spo2_val);
                latest_hr_ = hr_val;
                latest_vitals_valid_ = true;
            } else {
                latest_vitals_valid_ = false;
            }

            // Desplaza los últimos 75 samples para ventana deslizante continua
            constexpr int32_t kKeepSamples = kMax30102SampleBufferSize - 25;
            for (int32_t i = 0; i < kKeepSamples; ++i) {
                red_buffer_[i] = red_buffer_[i + 25];
                ir_buffer_[i] = ir_buffer_[i + 25];
            }
            sample_index_ = kKeepSamples;
        }
    }
}

bool SensorManager::readTelemetry(TelemetryPacket& out) {
    out = TelemetryPacket{};
    out.finger_detected = finger_detected_;
    out.battery_pct = readBatteryPct();

    // Lectura AHT20 (temperatura y humedad)
    if (health_.aht20_ok) {
        sensors_event_t humidity_evt{};
        sensors_event_t temp_evt{};
        aht20_.getEvent(&humidity_evt, &temp_evt);
        out.temperature_c = constrain(temp_evt.temperature, -40.0f, 85.0f);
        out.humidity_pct = constrain(humidity_evt.relative_humidity, 0.0f, 100.0f);
    } else {
        out.temperature_c = 20.0f;
        out.humidity_pct = 50.0f;
    }

    // Lectura BMP280 (presión barométrica en hPa)
    if (health_.bmp280_ok) {
        const float pressure_pa = bmp280_.readPressure();
        const float pressure_hpa = pressure_pa / 100.0f;
        out.pressure_hpa = constrain(pressure_hpa, 300.0f, 1100.0f);
    } else {
        out.pressure_hpa = kSeaLevelPressureHpa;
    }
    out.estimated_altitude_m = estimateAltitudeM(out.pressure_hpa);

    // Lectura MAX30102 (SpO2 y FC)
    if (health_.max30102_ok && latest_vitals_valid_ && finger_detected_) {
        out.spo2 = constrain(latest_spo2_, 50.0f, 100.0f);
        out.heart_rate = constrain(static_cast<int>(latest_hr_), 25, 240);
        out.valid_vitals = true;
    } else {
        out.valid_vitals = false;
    }

    return out.valid_vitals && health_.bmp280_ok;
}

float SensorManager::readBatteryPct() const {
    uint32_t mv_sum = 0;
    for (uint8_t i = 0; i < kBatteryAdcSamples; ++i) {
        mv_sum += analogReadMilliVolts(kBatteryAdcPin);
    }
    const float adc_v = (static_cast<float>(mv_sum) / kBatteryAdcSamples) / 1000.0f;
    const float battery_v = adc_v * kBatteryDividerRatio;
    const float pct =
        ((battery_v - kBatteryMinVoltage) / (kBatteryMaxVoltage - kBatteryMinVoltage)) * 100.0f;
    return constrain(pct, 0.0f, 100.0f);
}

float SensorManager::estimateAltitudeM(float pressure_hpa) {
    const float ratio = max(pressure_hpa, 1.0f) / kSeaLevelPressureHpa;
    return 44330.0f * (1.0f - powf(ratio, 0.190295f));
}

}  // namespace vitallink
