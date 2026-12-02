#include "network.h"

#include <ArduinoJson.h>
#include <HTTPClient.h>
#include <WiFi.h>
#include <ctime>

namespace vitallink {

void NetworkManager::begin() {
    WiFi.mode(WIFI_STA);
    WiFi.setAutoReconnect(true);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    last_reconnect_attempt_ms_ = millis();
}

bool NetworkManager::isWifiConnected() const {
    return WiFi.status() == WL_CONNECTED;
}

void NetworkManager::loop() {
    const uint32_t now = millis();

    if (!isWifiConnected()) {
        if (now - last_reconnect_attempt_ms_ >= kWifiReconnectIntervalMs) {
            last_reconnect_attempt_ms_ = now;
            Serial.println("[network] Reintentando conexion Wi-Fi...");
            WiFi.disconnect(false, false);
            WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
        }
        return;
    }

    if (!ntp_configured_) {
        configTime(0, 0, "pool.ntp.org", "time.nist.gov");
        ntp_configured_ = true;
    }

    if (count_ > 0 && (now - last_flush_attempt_ms_ >= 1000)) {
        last_flush_attempt_ms_ = now;
        flushQueueStep();
    }
}

void NetworkManager::stampUtcIfSynced(TelemetryPacket& packet) const {
    struct tm utc_tm{};
    if (getLocalTime(&utc_tm, 0) && utc_tm.tm_year >= (2024 - 1900)) {
        strftime(packet.timestamp_iso, sizeof(packet.timestamp_iso), "%Y-%m-%dT%H:%M:%SZ", &utc_tm);
        packet.has_timestamp = true;
    } else {
        packet.timestamp_iso[0] = '\0';
        packet.has_timestamp = false;
    }
}

bool NetworkManager::enqueue(const TelemetryPacket& packet) {
    ring_buffer_[tail_] = packet;
    tail_ = (tail_ + 1) % kOfflineBufferCapacity;

    if (count_ == kOfflineBufferCapacity) {
        // Buffer lleno: descarta la muestra más antigua para preservar telemetría reciente
        head_ = (head_ + 1) % kOfflineBufferCapacity;
    } else {
        count_++;
    }
    return true;
}

void NetworkManager::flushQueueStep() {
    if (count_ == 0 || !isWifiConnected()) {
        return;
    }

    const TelemetryPacket& next_packet = ring_buffer_[head_];
    if (postPacket(next_packet)) {
        head_ = (head_ + 1) % kOfflineBufferCapacity;
        count_--;
    }
}

bool NetworkManager::postPacket(const TelemetryPacket& packet) {
    JsonDocument doc;
    doc["device_id"] = DEVICE_ID;
    doc["spo2"] = packet.spo2;
    doc["heart_rate"] = packet.heart_rate;
    doc["pressure_hpa"] = packet.pressure_hpa;
    doc["temperature_c"] = packet.temperature_c;
    doc["humidity_pct"] = packet.humidity_pct;
    doc["battery_pct"] = packet.battery_pct;
    if (packet.has_timestamp && packet.timestamp_iso[0] != '\0') {
        doc["timestamp"] = packet.timestamp_iso;
    }
    doc["firmware_version"] = FIRMWARE_VERSION;

    String payload;
    serializeJson(doc, payload);

    HTTPClient http;
    http.setTimeout(kHttpTimeoutMs);
    if (!http.begin(BACKEND_TELEMETRY_URL)) {
        Serial.println("[network] ERROR: URL de backend invalida");
        return false;
    }

    http.addHeader("Content-Type", "application/json");
    const int http_code = http.POST(payload);
    http.end();

    if (http_code >= 200 && http_code < 300) {
        Serial.printf("[network] POST OK (%d) | cola restante: %u\n", http_code,
                      static_cast<unsigned>(count_ > 0 ? count_ - 1 : 0));
        return true;
    }

    Serial.printf("[network] POST fallido (codigo=%d), reteniendo en buffer offline\n", http_code);
    return false;
}

}  // namespace vitallink
