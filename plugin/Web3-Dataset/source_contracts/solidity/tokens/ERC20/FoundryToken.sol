// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";

/// @title FoundryToken
/// @notice Minimal ERC-20 used by the web3-platform Foundry scaffold.
/// @dev Fixed initial supply minted to deployer for deterministic testing.
contract FoundryToken is ERC20 {
    constructor() ERC20("FoundryToken", "FWT") {
        _mint(msg.sender, 1000 ether);
    }
}