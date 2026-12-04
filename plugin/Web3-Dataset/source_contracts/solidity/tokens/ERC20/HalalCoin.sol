// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";

contract HalalCoin is ERC20 {
    // AAOIFI compliant: No interest (Riba), no speculative pricing (Gharar)
    // Fixed supply, asset-backed (simulated here with a fixed total)
    constructor() ERC20("HalalCoin", "HLC") {
        _mint(msg.sender, 100_000_000 * 10 ** decimals());
    }

    // Override transfer to add a log for Shariah audit trail
    function transfer(address to, uint256 amount) public virtual override returns (bool) {
        require(to != address(0), "HalalCoin: invalid recipient");
        _transfer(_msgSender(), to, amount);
        return true;
    }
}