import { describe, expect, it } from "vitest";
import { isEvmAddress } from "@web3coders/security";

describe("backend auth basics", () => {
  it("validates address shape used by nonce endpoint", () => {
    expect(isEvmAddress("0x52908400098527886E0F7030069857D2E4169EE7")).toBe(true);
  });
});
