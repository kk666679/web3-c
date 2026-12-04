import { describe, expect, it } from "vitest";
import { ChainRegistry, DEFAULT_CHAINS } from "../src/index.js";

describe("ChainRegistry", () => {
  it("contains required EVM chains", () => {
    const registry = new ChainRegistry();
    const ids = registry.list().map((c) => c.id);
    expect(ids).toContain("ethereum-mainnet");
    expect(ids).toContain("polygon-mainnet");
    expect(ids).toContain("bsc-mainnet");
    expect(ids).toContain("arbitrum-one");
    expect(ids).toContain("optimism-mainnet");
    expect(ids).toContain("base-mainnet");
    expect(ids).toContain("avalanche-c");
  });

  it("includes Solana chains", () => {
    const registry = new ChainRegistry();
    expect(registry.solana().length).toBeGreaterThanOrEqual(1);
  });

  it("resolves by chainId", () => {
    const registry = new ChainRegistry();
    expect(registry.byChainId(1)?.id).toBe("ethereum-mainnet");
  });

  it("has valid capabilities", () => {
    for (const chain of DEFAULT_CHAINS) {
      expect(chain.capabilities.walletConnect).toBeTypeOf("boolean");
      expect(chain.nativeCurrency.symbol.length).toBeGreaterThan(0);
    }
  });
});
