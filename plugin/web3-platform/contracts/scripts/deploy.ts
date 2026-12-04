import { ethers } from "hardhat";

async function main() {
  const [deployer] = await ethers.getSigners();
  const token = await ethers.deployContract("Web3CodersToken", [deployer.address]);
  await token.waitForDeployment();
  console.log("Web3CodersToken:", await token.getAddress());
}

main().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
