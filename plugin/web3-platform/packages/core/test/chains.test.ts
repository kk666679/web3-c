import { describe, expect, it } from "vitest";
import { DEFAULT_CHAINS } from "../src/index.js";

describe("chains config", () => {
  it("has required target chains", () => {
    const required = ["ethereum-mainnet", "polygon-mainnet", "bsc-mainnet", "arbitrum-one", "optimism-mainnet", "base-mainnet", "avalanche-c", "solana-mainnet"];
    const ids = DEFAULT_CHAINS.map((c) => c.id);
    for (const id of required) expect(ids).toContain(id);
  });

  it("marks evm chains as typed-data capable", () => {
    for (const c of DEFAULT_CHAINS.filter((c) => c.type === "evm")) {
      expect(c.capabilities.signTypedData).toBe(true);
      expect(c.chainId).toBeTypeOf("number");
    }
  });
});
