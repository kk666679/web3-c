import { describe, expect, it } from "vitest";
import { NonceStore, isEvmAddress, previewTransaction } from "../src/index.js";

describe("security", () => {
  it("validates evm addresses", () => {
    expect(isEvmAddress("0x52908400098527886E0F7030069857D2E4169EE7")).toBe(true);
    expect(isEvmAddress("0xbad")).toBe(false);
  });

  it("issues and consumes nonce once", () => {
    const store = new NonceStore();
    const record = store.issue("0x52908400098527886E0F7030069857D2E4169EE7", 1000);
    expect(store.consume(record.nonce, record.address)).toBe(true);
    expect(store.consume(record.nonce, record.address)).toBe(false);
  });

  it("creates tx preview warnings", () => {
    const preview = previewTransaction({ chainId: "ethereum-mainnet", to: "0x52908400098527886E0F7030069857D2E4169EE7", value: "1", data: "0x1234" });
    expect(preview.warnings.length).toBeGreaterThan(0);
  });
});
