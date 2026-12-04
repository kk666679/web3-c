// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

// AAOIFI Shariah Standard No. 8: Murabaha (Cost-Plus Sale)
// No interest – simply a fixed markup over the cost price.
contract MurabahaLending {
    address public buyer;
    address public seller;
    uint256 public costPrice;
    uint256 public markupPercentage;
    uint256 public salePrice;
    bool public settled;

    constructor(address _seller, uint256 _costPrice, uint256 _markup) {
        require(_markup > 0 && _markup <= 20, "Markup must be 1-20% (Shariah compliant)");
        buyer = msg.sender;
        seller = _seller;
        costPrice = _costPrice;
        markupPercentage = _markup;
        salePrice = _costPrice + (_costPrice * _markup) / 100;
    }

    function settle() external payable {
        require(!settled, "Already settled");
        require(msg.sender == buyer, "Only buyer can settle");
        require(msg.value == salePrice, "Exact sale price required");
        settled = true;
        payable(seller).transfer(msg.value);
    }
}