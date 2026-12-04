// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";

contract YieldToken is ERC20 {
    uint256 public constant RATE = 5; // 5% annualised – Riba (interest)

    constructor() ERC20("YieldToken", "YLD") {
        _mint(msg.sender, 1000 * 10 ** decimals());
    }

    // Interest accrual – non-compliant with AAOIFI
    function accrueInterest(address user) public {
        uint256 balance = balanceOf(user);
        uint256 interest = (balance * RATE) / 100;
        _mint(user, interest);
    }
}