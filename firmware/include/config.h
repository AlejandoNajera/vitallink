#pragma once

#include <Arduino.h>

#if __has_include("secrets.h")
#include "secrets.h"
#else
#include "secrets.example.h"
#endif

#ifndef FIRMWARE_VERSION
#define FIRMWARE_VERSION "0.1.0"
#endif

namespace vitallink {

// Bus I2C compartido (ESP32-WROOM)
constexpr int kI2cSdaPin = 21;
constexpr int kI2cSclPin = 22;
constexpr uint32_t kI2cClockHz = 100000;

// Direcciones I2C oficiales (sin colisiones)
constexpr uint8_t kAht20I2cAddr = 0x38;
constexpr uint8_t kOledI2cAddr = 0x3C;
constexpr uint8_t kMax30102I2cAddr = 0x57;
constexpr uint8_t kBmp280PrimaryAddr = 0x77;
constexpr uint8_t kBmp280SecondaryAddr = 0x76;

// Pantalla OLED SSD1306 (I2C)
constexpr uint8_t kOledWidth = 128;
constexpr uint8_t kOledHeight = 64;
constexpr int8_t kOledResetPin = -1;

// Lectura ADC de batería LiPo 2000mAh (cargador TP4056) con divisor resistivo
constexpr int kBatteryAdcPin = 34;  // ADC1_CH6 (solo entrada, seguro con Wi-Fi)
constexpr float kBatteryDividerRatio = 2.0f;  // Ej. R1=100k, R2=100k
constexpr float kBatteryMinVoltage = 3.30f;
constexpr float kBatteryMaxVoltage = 4.20f;
constexpr uint8_t kBatteryAdcSamples = 16;

// Presión de referencia a nivel del mar (ISA) para estimación local en OLED
constexpr float kSeaLevelPressureHpa = 1013.25f;

// Intervalos no bloqueantes (ms)
constexpr uint32_t kTelemetryIntervalMs = 15000;
constexpr uint32_t kDisplayRefreshMs = 1000;
constexpr uint32_t kWifiReconnectIntervalMs = 10000;
constexpr uint32_t kHttpTimeoutMs = 5000;

// Buffer circular offline en RAM
constexpr size_t kOfflineBufferCapacity = 60;

// Detección de dedo en MAX30102
constexpr uint32_t kMax30102FingerThreshold = 50000;
constexpr int32_t kMax30102SampleBufferSize = 100;

}  // namespace vitallink
