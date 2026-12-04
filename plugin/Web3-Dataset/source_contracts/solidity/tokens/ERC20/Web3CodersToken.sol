// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";

/// @title Web3CodersToken
/// @notice Platform utility ERC-20 for Web3Coders web3-platform demos.
/// @dev Minting restricted to owner; initial supply minted to deployer/owner.
contract Web3CodersToken is ERC20, Ownable {
    constructor(address initialOwner) ERC20("Web3Coders Token", "W3C") Ownable(initialOwner) {
        _mint(initialOwner, 1_000_000 ether);
    }

    function mint(address to, uint256 amount) external onlyOwner {
        _mint(to, amount);
    }
}