// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";

contract AaveLikePool {
    IERC20 public asset;
    uint256 public liquidity;
    uint256 public variableBorrowRate = 5; // Interest – non-compliant

    constructor(address _asset) {
        asset = IERC20(_asset);
    }

    function deposit(uint256 amount) public {
        asset.transferFrom(msg.sender, address(this), amount);
        liquidity += amount;
    }

    function borrow(uint256 amount) public {
        require(amount <= liquidity, "Insufficient liquidity");
        liquidity -= amount;
        asset.transfer(msg.sender, amount);
        // Interest accrues – Riba
    }
}