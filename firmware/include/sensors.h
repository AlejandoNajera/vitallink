#pragma once

#include <Adafruit_AHTX0.h>
#include <Adafruit_BMP280.h>
#include <MAX30105.h>

#include "config.h"
#include "telemetry_types.h"

namespace vitallink {

class SensorManager {
  public:
    bool begin();
    void pollMax30102();
    bool readTelemetry(TelemetryPacket& out);
    SensorHealth health() const { return health_; }

  private:
    float readBatteryPct() const;
    static float estimateAltitudeM(float pressure_hpa);

    MAX30105 max30102_;
    Adafruit_AHTX0 aht20_;
    Adafruit_BMP280 bmp280_;
    SensorHealth health_;

    uint32_t ir_buffer_[kMax30102SampleBufferSize] = {0};
    uint32_t red_buffer_[kMax30102SampleBufferSize] = {0};
    int32_t sample_index_ = 0;

    float latest_spo2_ = 0.0f;
    int32_t latest_hr_ = 0;
    bool latest_vitals_valid_ = false;
    bool finger_detected_ = false;
};

}  // namespace vitallink
