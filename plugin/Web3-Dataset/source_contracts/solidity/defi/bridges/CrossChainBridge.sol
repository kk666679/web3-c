// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/access/Ownable.sol";

// INTENTIONAL VULNERABILITY: Reentrancy in withdraw() – see security_audit in test.jsonl
contract CrossChainBridge is Ownable {
    IERC20 public token;
    mapping(uint256 => bool) public processedDeposits;
    mapping(address => uint256) public balances;

    event Deposited(address indexed user, uint256 amount, uint256 chainId);
    event Withdrawn(address indexed user, uint256 amount, uint256 targetChain);

    constructor(address _token) {
        token = IERC20(_token);
    }

    function deposit(uint256 amount, uint256 sourceChainId) external {
        require(amount > 0, "Amount must be > 0");
        require(!processedDeposits[sourceChainId], "Chain already processed");
        token.transferFrom(msg.sender, address(this), amount);
        balances[msg.sender] += amount;
        processedDeposits[sourceChainId] = true;
        emit Deposited(msg.sender, amount, sourceChainId);
    }

    // VULNERABLE: balances updated AFTER external call (reentrancy)
    function withdraw(uint256 amount, uint256 targetChainId) external onlyOwner {
        require(balances[msg.sender] >= amount, "Insufficient balance");
        token.transfer(msg.sender, amount);
        balances[msg.sender] -= amount; // Should be before transfer!
        emit Withdrawn(msg.sender, amount, targetChainId);
    }

    receive() external payable {}
}