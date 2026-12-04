import { describe, expect, it } from "vitest";
import { RpcProviderManager } from "../src/rpc.js";
import type { ChainConfig } from "../src/types.js";

const chain: ChainConfig = {
  id: "test-evm", chainId: 1, type: "evm", category: "ethereum", name: "Test", shortName: "t", testnet: true,
  nativeCurrency: { name: "Ether", symbol: "ETH", decimals: 18 },
  rpc: { primary: "https://rpc1.example", fallbacks: ["https://rpc2.example"] },
  capabilities: { walletConnect: true, smartContracts: true, nft: true, defi: true, signTypedData: true },
};

describe("RpcProviderManager", () => {
  it("dedupes endpoints", () => {
    const mgr = new RpcProviderManager({ ...chain, rpc: { primary: "https://a", fallbacks: ["https://a", "https://b"] } });
    expect(mgr.endpoints()).toEqual(["https://a", "https://b"]);
  });

  it("throws when no endpoints", async () => {
    const mgr = new RpcProviderManager({ ...chain, rpc: {} });
    await expect(mgr.call({ method: "eth_chainId" })).rejects.toThrow(/No RPC endpoints/);
  });
});
