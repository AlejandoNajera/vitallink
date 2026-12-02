#include "display.h"

#include <Wire.h>

namespace vitallink {

DisplayManager::DisplayManager()
    : oled_(kOledWidth, kOledHeight, &Wire, kOledResetPin) {}

bool DisplayManager::begin() {
    ready_ = oled_.begin(SSD1306_SWITCHCAPVCC, kOledI2cAddr);
    if (!ready_) {
        Serial.println("[display] WARN: OLED SSD1306 no detectado en 0x3C");
        return false;
    }
    oled_.clearDisplay();
    oled_.setTextColor(SSD1306_WHITE);
    oled_.display();
    return true;
}

void DisplayManager::showBootScreen() {
    if (!ready_) {
        return;
    }
    oled_.clearDisplay();
    oled_.setTextSize(2);
    oled_.setCursor(8, 12);
    oled_.println("VitalLink");
    oled_.setTextSize(1);
    oled_.setCursor(8, 38);
    oled_.print("FW v");
    oled_.println(FIRMWARE_VERSION);
    oled_.setCursor(8, 50);
    oled_.println("Iniciando sensores...");
    oled_.display();
}

void DisplayManager::render(const TelemetryPacket& packet,
                            bool wifi_connected,
                            size_t queued_count) {
    if (!ready_) {
        return;
    }

    oled_.clearDisplay();
    oled_.setTextSize(1);

    // Barra superior: estado Wi-Fi, cola offline y batería LiPo
    oled_.setCursor(0, 0);
    oled_.print(wifi_connected ? "WiFi:OK" : "WiFi:--");
    if (queued_count > 0) {
        oled_.print(" Q:");
        oled_.print(queued_count);
    }
    oled_.setCursor(82, 0);
    oled_.printf("Bat:%3.0f%%", packet.battery_pct);
    oled_.drawLine(0, 10, kOledWidth - 1, 10, SSD1306_WHITE);

    // SpO2 y Frecuencia Cardíaca (MAX30102)
    oled_.setCursor(0, 15);
    oled_.setTextSize(2);
    if (packet.valid_vitals) {
        oled_.printf("SpO2:%2.0f%%", packet.spo2);
        oled_.setTextSize(1);
        oled_.setCursor(0, 35);
        oled_.printf("FC: %d bpm", packet.heart_rate);
    } else if (packet.finger_detected) {
        oled_.setTextSize(1);
        oled_.println("Midiendo SpO2/FC...");
    } else {
        oled_.setTextSize(1);
        oled_.println("Coloque el dedo");
    }

    // Presión BMP280 y altitud estimada
    oled_.setTextSize(1);
    oled_.setCursor(0, 46);
    oled_.printf("P:%.1fhPa Alt:%.0fm", packet.pressure_hpa, packet.estimated_altitude_m);

    // Temperatura y humedad AHT20
    oled_.setCursor(0, 56);
    oled_.printf("T:%.1fC  H:%.0f%%", packet.temperature_c, packet.humidity_pct);

    oled_.display();
}

}  // namespace vitallink
