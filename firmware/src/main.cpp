#include <Arduino.h>

#include "config.h"
#include "display.h"
#include "network.h"
#include "sensors.h"
#include "telemetry_types.h"

namespace {

vitallink::SensorManager g_sensors;
vitallink::DisplayManager g_display;
vitallink::NetworkManager g_network;
vitallink::TelemetryPacket g_latest_packet;

uint32_t g_last_telemetry_ms = 0;
uint32_t g_last_display_ms = 0;

}  // namespace

void setup() {
    Serial.begin(115200);
    delay(200);
    Serial.printf("\n[VitalLink] Iniciando firmware v%s (%s)\n", FIRMWARE_VERSION, DEVICE_ID);

    g_sensors.begin();
    g_display.begin();
    g_display.showBootScreen();
    g_network.begin();
}

void loop() {
    g_sensors.pollMax30102();
    g_network.loop();

    const uint32_t now = millis();

    if (now - g_last_telemetry_ms >= vitallink::kTelemetryIntervalMs) {
        g_last_telemetry_ms = now;
        const bool ready_to_send = g_sensors.readTelemetry(g_latest_packet);
        if (ready_to_send) {
            g_network.stampUtcIfSynced(g_latest_packet);
            g_network.enqueue(g_latest_packet);
        }
    }

    if (now - g_last_display_ms >= vitallink::kDisplayRefreshMs) {
        g_last_display_ms = now;
        g_display.render(g_latest_packet, g_network.isWifiConnected(), g_network.queuedCount());
    }
}
