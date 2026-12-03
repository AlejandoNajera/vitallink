import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";

describe("VitalLink Dashboard", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new Error("Offline in unit test"))
    );
  });

  it("renders synthetic high-altitude normal telemetry and critical silent hypoxia alert", () => {
    render(<App />);

    // Cambiar a modo sintético (inicia en 3400m normal)
    fireEvent.click(screen.getByRole("button", { name: "Sintético" }));

    expect(screen.getByTestId("card-spo2")).toHaveTextContent("90.5%");
    expect(screen.getByTestId("card-altitude")).toHaveTextContent("3402 m");
    expect(screen.getByTestId("card-pressure")).toHaveTextContent("666.0 hPa");
    expect(screen.queryByTestId("critical-alert-banner")).not.toBeInTheDocument();
    expect(screen.getByTestId("alerts-empty")).toBeInTheDocument();

    // Cambiar a escenario 4300m hipoxia silenciosa crítica
    fireEvent.change(screen.getByLabelText("Escenario sintético"), {
      target: { value: "4300m_hypoxia" },
    });

    const banner = screen.getByTestId("critical-alert-banner");
    expect(banner).toBeInTheDocument();
    expect(banner).toHaveTextContent("CRITICAL");
    expect(banner).toHaveTextContent("75.5%");
    expect(banner).toHaveTextContent("MOCKED");
    expect(screen.getByTestId("alerts-list")).toHaveTextContent(
      "twilio_whatsapp_mock"
    );
  });
});
