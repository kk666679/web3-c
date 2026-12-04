// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "forge-std/Test.sol";
import "../src/FoundryToken.sol";

contract FoundryTokenTest is Test {
    function testInitialSupply() public {
        FoundryToken token = new FoundryToken();
        assertEq(token.totalSupply(), 1000 ether);
    }
}
