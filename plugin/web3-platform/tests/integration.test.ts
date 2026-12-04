import { describe, expect, it } from "vitest";
import { ChainRegistry } from "@web3coders/core";
import { NonceStore, isEvmAddress } from "@web3coders/security";

describe("platform integration", () => {
  it("has required chains and security primitives", () => {
    const registry = new ChainRegistry();
    expect(registry.byChainId(137)?.name).toBe("Polygon");
    expect(isEvmAddress("0x52908400098527886E0F7030069857D2E4169EE7")).toBe(true);
    const nonce = new NonceStore().issue("0x52908400098527886E0F7030069857D2E4169EE7");
    expect(nonce.nonce.length).toBeGreaterThan(10);
  });

  it("includes storefront contracts in platform scope", async () => {
    const fs = await import("node:fs");
    const path = await import("node:path");
    const base = path.resolve(process.cwd(), "..", "contracts", "contracts");
    expect(fs.existsSync(path.join(base, "Web3CodersStorefront.sol"))).toBe(true);
  });
});