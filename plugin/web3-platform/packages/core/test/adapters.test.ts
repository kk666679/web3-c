import { describe, expect, it } from "vitest";
import { createChainAdapter, DEFAULT_CHAINS } from "../src/index.js";

describe("adapters", () => {
  it("creates EVM adapter for Ethereum", () => {
    const chain = DEFAULT_CHAINS.find((c) => c.id === "ethereum-mainnet")!;
    const adapter = createChainAdapter(chain);
    expect(adapter.chain.type).toBe("evm");
  });

  it("creates Solana adapter", () => {
    const chain = DEFAULT_CHAINS.find((c) => c.id === "solana-mainnet")!;
    const adapter = createChainAdapter(chain);
    expect(adapter.chain.type).toBe("solana");
  });
});
