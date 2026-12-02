#pragma once

#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#include "config.h"
#include "telemetry_types.h"

namespace vitallink {

class DisplayManager {
  public:
    DisplayManager();
    bool begin();
    void showBootScreen();
    void render(const TelemetryPacket& packet, bool wifi_connected, size_t queued_count);

  private:
    Adafruit_SSD1306 oled_;
    bool ready_ = false;
};

}  // namespace vitallink
