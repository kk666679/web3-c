import assert from "node:assert/strict";
import { ethers } from "hardhat";

describe("Web3CodersToken", function () {
  it("mints initial supply to owner", async function () {
    const [owner] = await ethers.getSigners();
    const token = await ethers.deployContract("Web3CodersToken", [owner.address]);
    await token.waitForDeployment();
    assert.equal(await token.balanceOf(owner.address), 1_000_000n * 10n ** 18n);
  });
});
