import { describe, expect, it } from "vitest";
import { buildApprovalTx, UniswapV2QuoteAdapter } from "../src/index.js";

describe("defi", () => {
  it("builds approval tx with warning", async () => {
    const tx = buildApprovalTx("0x52908400098527886E0F7030069857D2E4169EE7", "0x8617E340B3D01FA5F11F306F4090FD50E238070D", 1n);
    expect(tx.functionName).toBe("approve");
    expect(tx.warnings.length).toBeGreaterThan(0);
  });

  it("returns quote with slippage warning", async () => {
    const adapter = new UniswapV2QuoteAdapter();
    const quote = await adapter.getQuote({
      chainId: "ethereum-mainnet",
      tokenIn: "0x52908400098527886E0F7030069857D2E4169EE7",
      tokenOut: "0x8617E340B3D01FA5F11F306F4090FD50E238070D",
      amountIn: 1000n,
      slippageBps: 50,
      recipient: "0x52908400098527886E0F7030069857D2E4169EE7",
    });
    expect(quote.minAmountOut).toBe(995n);
  });
});
