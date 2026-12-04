import { describe, expect, it } from "vitest";
import { ipfsToHttp, NftMetadataSchema } from "../src/index.js";

describe("nft", () => {
  it("converts ipfs uri", () => {
    expect(ipfsToHttp("ipfs://abc")).toBe("https://ipfs.io/ipfs/abc");
  });
  it("validates metadata shape", () => {
    const parsed = NftMetadataSchema.parse({ name: "N", image: "ipfs://x" });
    expect(parsed.name).toBe("N");
  });
});
