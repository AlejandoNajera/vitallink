import { expect, test } from "@playwright/test";

test.describe("VitalLink Clinical Dashboard E2E", () => {
  test("loads cleanly with zero console or page errors and renders normal 3400m telemetry", async ({
    page,
  }) => {
    const consoleErrors: string[] = [];
    const pageErrors: string[] = [];

    page.on("console", (msg) => {
      if (msg.type() === "error") {
        consoleErrors.push(msg.text());
      }
    });
    page.on("pageerror", (err) => {
      pageErrors.push(err.message);
    });

    await page.route("**/api/v1/devices/*/latest", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          device_id: "esp32-vl-001",
          name: "VitalLink Nodo 3400m",
          firmware_version: "0.1.0",
          is_active: true,
          last_seen_at: "2026-12-02T17:30:00Z",
          open_alerts_count: 0,
          latest_reading: {
            id: 42,
            device_id: "esp32-vl-001",
            spo2: 90.5,
            heart_rate: 82,
            pressure_hpa: 666.0,
            temperature_c: 11.8,
            humidity_pct: 49.0,
            estimated_altitude_m: 3402.0,
            battery_pct: 88.0,
            timestamp: "2026-12-02T17:30:00Z",
          },
        }),
      });
    });

    await page.route("**/api/v1/alerts*", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([]),
      });
    });

    await page.goto("/");

    await expect(
      page.getByRole("heading", { name: /VitalLink Monitor Clínico/i })
    ).toBeVisible();
    await expect(page.getByTestId("card-spo2")).toContainText("90.5%");
    await expect(page.getByTestId("card-hr")).toContainText("82 bpm");
    await expect(page.getByTestId("card-altitude")).toContainText("3402 m");
    await expect(page.getByTestId("card-pressure")).toContainText("666.0 hPa");
    await expect(page.getByTestId("card-battery")).toContainText("88%");
    await expect(page.getByTestId("chart-threshold-label")).toContainText(
      "Warning 86%"
    );
    await expect(page.getByTestId("critical-alert-banner")).toHaveCount(0);
    await expect(page.getByTestId("alerts-empty")).toBeVisible();

    expect(consoleErrors).toEqual([]);
    expect(pageErrors).toEqual([]);
  });

  test("highlights critical silent hypoxia alert at 4300m with mocked Twilio WhatsApp status", async ({
    page,
  }) => {
    const consoleErrors: string[] = [];
    const pageErrors: string[] = [];

    page.on("console", (msg) => {
      if (msg.type() === "error") {
        consoleErrors.push(msg.text());
      }
    });
    page.on("pageerror", (err) => {
      pageErrors.push(err.message);
    });

    await page.route("**/api/v1/devices/*/latest", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          device_id: "esp32-vl-001",
          name: "VitalLink Nodo 4300m",
          firmware_version: "0.1.0",
          is_active: true,
          last_seen_at: "2026-12-02T17:45:00Z",
          open_alerts_count: 1,
          latest_reading: {
            id: 99,
            device_id: "esp32-vl-001",
            spo2: 75.5,
            heart_rate: 85,
            pressure_hpa: 593.0,
            temperature_c: 5.4,
            humidity_pct: 44.0,
            estimated_altitude_m: 4302.0,
            battery_pct: 79.0,
            timestamp: "2026-12-02T17:45:00Z",
          },
        }),
      });
    });

    await page.route("**/api/v1/alerts*", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            id: 501,
            device_id: "esp32-vl-001",
            reading_id: 99,
            alert_type: "SILENT_HYPOXIA",
            severity: "CRITICAL",
            status: "OPEN",
            spo2_observed: 75.5,
            spo2_threshold: 77.0,
            estimated_altitude_m: 4302.0,
            detection_latency_s: 30.0,
            message:
              "[VitalLink CRITICAL] Posible hipoxia silenciosa en esp32-vl-001: SpO2=75.5% (< 77.0%), FC=85 bpm, altitud=4302 m (BMP280=593.0 hPa), latencia=30.0s.",
            notification_channel: "twilio_whatsapp_mock",
            notification_status: "MOCKED",
            notification_sid: "MOCK_SM_E2E_001",
            triggered_at: "2026-12-02T17:45:00Z",
          },
        ]),
      });
    });

    await page.goto("/");

    const banner = page.getByTestId("critical-alert-banner");
    await expect(banner).toBeVisible();
    await expect(banner).toContainText("CRITICAL");
    await expect(banner).toContainText("75.5%");
    await expect(banner).toContainText("30.0 s");
    await expect(banner).toContainText("MOCKED");

    const alertItem = page.getByTestId("alert-item-501");
    await expect(alertItem).toBeVisible();
    await expect(alertItem).toContainText("WhatsApp/Twilio: MOCKED");
    await expect(alertItem).toContainText("twilio_whatsapp_mock");

    expect(consoleErrors).toEqual([]);
    expect(pageErrors).toEqual([]);
  });
});
