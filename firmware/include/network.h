#pragma once

#include <Arduino.h>

#include "config.h"
#include "telemetry_types.h"

namespace vitallink {

class NetworkManager {
  public:
    void begin();
    void loop();
    bool isWifiConnected() const;
    bool enqueue(const TelemetryPacket& packet);
    size_t queuedCount() const { return count_; }
    void stampUtcIfSynced(TelemetryPacket& packet) const;

  private:
    void flushQueueStep();
    bool postPacket(const TelemetryPacket& packet);

    TelemetryPacket ring_buffer_[kOfflineBufferCapacity];
    size_t head_ = 0;   // Índice más antiguo (siguiente a enviar)
    size_t tail_ = 0;   // Próxima posición de escritura
    size_t count_ = 0;

    uint32_t last_reconnect_attempt_ms_ = 0;
    uint32_t last_flush_attempt_ms_ = 0;
    bool ntp_configured_ = false;
};

}  // namespace vitallink
