// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";

contract UniswapV2Clone {
    IERC20 public token0;
    IERC20 public token1;
    uint256 public reserve0;
    uint256 public reserve1;

    constructor(address _token0, address _token1) {
        token0 = IERC20(_token0);
        token1 = IERC20(_token1);
    }

    function addLiquidity(uint256 amount0, uint256 amount1) public {
        token0.transferFrom(msg.sender, address(this), amount0);
        token1.transferFrom(msg.sender, address(this), amount1);
        reserve0 += amount0;
        reserve1 += amount1;
    }

    function swap(uint256 amount0Out, uint256 amount1Out) public {
        require(amount0Out == 0 || amount1Out == 0, "One output must be zero");
        require(amount0Out <= reserve0 && amount1Out <= reserve1, "Insufficient reserves");

        if (amount0Out > 0) {
            token0.transfer(msg.sender, amount0Out);
            reserve0 -= amount0Out;
        }
        if (amount1Out > 0) {
            token1.transfer(msg.sender, amount1Out);
            reserve1 -= amount1Out;
        }
    }
}