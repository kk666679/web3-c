import { describe, expect, it, vi } from "vitest";
import { Web3ApiClient } from "../src/index.js";

describe("api-client", () => {
  it("posts json", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ token: "t" }) });
    (globalThis as any).fetch = fetchMock;
    const client = new Web3ApiClient({ baseUrl: "http://localhost:8787" });
    const res = await client.verifySignature({ address: "0x1", message: "m", signature: "0xs" });
    expect(res.token).toBe("t");
  });
});
