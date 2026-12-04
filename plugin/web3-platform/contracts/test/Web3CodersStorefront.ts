import { expect } from "chai";
import { ethers } from "hardhat";

describe("Web3CodersStorefront", function () {
  async function deploy() {
    const [owner, seller, buyer, feeRecipient] = await ethers.getSigners();
    const Store = await ethers.getContractFactory("Web3CodersStorefront");
    const store = await Store.deploy(owner.address, feeRecipient.address, 250);
    await store.waitForDeployment();

    const Token = await ethers.getContractFactory("Web3CodersToken");
    const token = await Token.deploy(owner.address);
    await token.waitForDeployment();
    await token.mint(buyer.address, ethers.parseEther("1000"));

    return { store, token, owner, seller, buyer, feeRecipient };
  }

  it("lists and purchases product with native payment", async function () {
    const { store, seller, buyer, feeRecipient } = await deploy();
    await store.connect(seller).listProduct(ethers.ZeroAddress, ethers.parseEther("1"), 5, "ipfs://product-1");
    await expect(store.connect(buyer).purchase(1, 2, { value: ethers.parseEther("2") }))
      .to.emit(store, "ProductPurchased");

    const product = await store.getProduct(1);
    expect(product.stock).to.equal(3n);
    expect(await store.pendingNativeWithdrawals(seller.address)).to.equal(ethers.parseEther("1.95"));
    expect(await store.pendingNativeWithdrawals(feeRecipient.address)).to.equal(ethers.parseEther("0.05"));
  });

  it("purchases with ERC20 and supports withdrawals", async function () {
    const { store, token, seller, buyer, feeRecipient } = await deploy();
    await store.connect(seller).listProduct(await token.getAddress(), ethers.parseEther("10"), 3, "ipfs://product-2");
    await token.connect(buyer).approve(await store.getAddress(), ethers.parseEther("20"));
    await store.connect(buyer).purchase(1, 2);

    await store.connect(seller).withdrawToken(await token.getAddress());
    await store.connect(feeRecipient).withdrawToken(await token.getAddress());

    expect(await token.balanceOf(seller.address)).to.equal(ethers.parseEther("19.5"));
    expect(await token.balanceOf(feeRecipient.address)).to.equal(ethers.parseEther("0.5"));
  });

  it("blocks invalid purchases and non-seller updates", async function () {
    const { store, seller, buyer } = await deploy();
    await store.connect(seller).listProduct(ethers.ZeroAddress, ethers.parseEther("1"), 1, "ipfs://p");
    await expect(store.connect(buyer).updateProduct(1, ethers.parseEther("2"), 1, true, "ipfs://x")).to.be.reverted;
    await expect(store.connect(buyer).purchase(1, 2, { value: ethers.parseEther("2") })).to.be.reverted;
  });
});