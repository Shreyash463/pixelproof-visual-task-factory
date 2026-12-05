import { describe, expect, it, vi } from "vitest";
import { ApiError, apiClient } from "../api/client";

describe("apiClient", () => {
  it("constructs query parameters for listTasks", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ total: 0, limit: 9, offset: 0, items: [] }),
    });
    vi.stubGlobal("fetch", mockFetch);

    const res = await apiClient.listTasks({
      split: "hard",
      chart_type: "bar",
      difficulty: "hard",
      q: "revenue",
      limit: 9,
      offset: 0,
    });
    expect(res.total).toBe(0);
    const calledUrl = mockFetch.mock.calls[0][0] as string;
    expect(calledUrl).toContain("split=hard");
    expect(calledUrl).toContain("chart_type=bar");
    expect(calledUrl).toContain("difficulty=hard");
    expect(calledUrl).toContain("q=revenue");
    vi.unstubAllGlobals();
  });

  it("constructs split parameter for getFailures", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ total: 0, items: [] }),
    });
    vi.stubGlobal("fetch", mockFetch);

    await apiClient.getFailures("gemini-3.1-flash-lite", 12, "hard", "rank_k", 9);
    const calledUrl = mockFetch.mock.calls[0][0] as string;
    expect(calledUrl).toContain("model=gemini-3.1-flash-lite");
    expect(calledUrl).toContain("split=hard");
    expect(calledUrl).toContain("question_type=rank_k");
    expect(calledUrl).toContain("offset=9");
    vi.unstubAllGlobals();
  });

  it("throws ApiError with status and detail on 429 response", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 429,
      json: async () => ({ detail: "Quota reached" }),
    });
    vi.stubGlobal("fetch", mockFetch);

    await expect(apiClient.evaluateOne("pp_00000001")).rejects.toEqual(
      expect.objectContaining({ status: 429, message: "Quota reached" })
    );
    expect(new ApiError(429, "Quota reached").status).toBe(429);
    vi.unstubAllGlobals();
  });
});
