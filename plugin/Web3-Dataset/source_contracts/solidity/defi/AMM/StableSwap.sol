// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";

contract StableSwap {
    IERC20 public constant TOKEN_A = IERC20(0xA...); // mock
    IERC20 public constant TOKEN_B = IERC20(0xB...); // mock
    uint256 public constant AMPLIFIER = 100;

    function swap(uint256 amountIn, address tokenIn) public returns (uint256) {
        // Simplified stableswap curve (constant product + amplification)
        // Real implementation omitted for brevity – placeholder logic
        require(tokenIn == address(TOKEN_A) || tokenIn == address(TOKEN_B), "Invalid token");
        return amountIn * AMPLIFIER / 100; // mock rate
    }
}