import { beforeEach, describe, expect, it } from "vitest";
import { demoApiFetch } from "../lib/demoApi";

describe("demoApi static mode", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it("logs in demo user and returns synthetic trend with gap preserved", async () => {
    const login = await demoApiFetch<{ user: { role: string }; access_token: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email: "demo@example.com", password: "DemoUser123!" }),
    });
    expect(login.user.role).toBe("USER");

    const trend = await demoApiFetch<{
      has_enough_for_trend: boolean;
      points: { value: number | null; range_status: string }[];
      outlier_status: string;
    }>("/results/trends?test=hemoglobin");

    expect(trend.has_enough_for_trend).toBe(true);
    expect(trend.outlier_status).toBe("OK");
    expect(trend.points.some((p) => p.value === null && p.range_status === "MISSING_IN_REPORT")).toBe(true);
  });

  it("enforces admin role on demo admin routes", async () => {
    await demoApiFetch("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email: "demo@example.com", password: "DemoUser123!" }),
    });
    await expect(demoApiFetch("/admin/stats")).rejects.toThrow(/Admin permission required/i);
  });
});
