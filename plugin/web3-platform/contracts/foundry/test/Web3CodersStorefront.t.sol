// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "forge-std/Test.sol";
import "../src/Web3CodersStorefront.sol";
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";

contract MockPayToken is ERC20 {
    constructor() ERC20("MockPay", "MPAY") { _mint(msg.sender, 1_000_000 ether); }
}

contract Web3CodersStorefrontTest is Test {
    Web3CodersStorefront store;
    MockPayToken pay;
    address owner = address(0x1);
    address seller = address(0x2);
    address buyer = address(0x3);
    address feeRecipient = address(0x4);

    function setUp() public {
        vm.startPrank(owner);
        store = new Web3CodersStorefront(owner, feeRecipient, 250);
        pay = new MockPayToken();
        pay.transfer(buyer, 1000 ether);
        vm.stopPrank();
    }

    function testListAndBuyNative() public {
        vm.prank(seller);
        uint256 productId = store.listProduct(address(0), 1 ether, 5, "ipfs://product");
        vm.deal(buyer, 2 ether);
        vm.prank(buyer);
        store.purchase{value: 2 ether}(productId, 2);
        assertEq(store.getProduct(productId).stock, 3);
        assertEq(store.pendingNativeWithdrawals(seller), 1.95 ether);
        assertEq(store.pendingNativeWithdrawals(feeRecipient), 0.05 ether);
    }

    function testBuyErc20() public {
        vm.prank(seller);
        uint256 productId = store.listProduct(address(pay), 10 ether, 3, "ipfs://product2");
        vm.startPrank(buyer);
        pay.approve(address(store), 20 ether);
        store.purchase(productId, 2);
        vm.stopPrank();
        vm.prank(seller);
        store.withdrawToken(address(pay));
        assertEq(pay.balanceOf(seller), 19.5 ether);
    }
}