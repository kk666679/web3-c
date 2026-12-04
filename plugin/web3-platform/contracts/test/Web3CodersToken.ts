import { expect } from "chai";
import { ethers } from "hardhat";

describe("Web3CodersToken", function () {
  it("mints initial supply to owner", async function () {
    const [owner] = await ethers.getSigners();
    const token = await ethers.deployContract("Web3CodersToken", [owner.address]);
    await token.waitForDeployment();
    expect(await token.balanceOf(owner.address)).to.equal(1_000_000n * 10n ** 18n);
  });
});
