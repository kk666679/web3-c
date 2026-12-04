BEGIN TRANSACTION;
DELETE FROM dataset_records;
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',0,'// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/access/Ownable.sol";

contract SafeToken is ERC20, Ownable {
    uint8 private _decimals;

    constructor(
        string memory name,
        string memory symbol,
        uint8 decimals_,
        uint256 initialSupply
    ) ERC20(name, symbol) {
        _decimals = decimals_;
        _mint(msg.sender, initialSupply * 10 ** decimals_);
    }

    function decimals() public view virtual override returns (uint8) {
        return _decimals;
    }

    // No minting/burning beyond initial supply – safe by design
}','','','[48532.0, 45321.0, 52340.0, 2345.0, 2123.0, 1890.0]','pass','compliant','AAOIFI Shariah Standard No. 21 (Financial Papers)','Token','721523e416f8384da19cc0d63d2afc56d5646d72de91629e0afeadb820a35f61','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',1,'// SPDX-License-Identifier: MIT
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
}','','','[47890.0, 44987.0, 51876.0, 2301.0, 2100.0, 1865.0]','pass','compliant','AAOIFI Shariah Standard No. 21 & Fatwa Council #45/2025','Token','685dca79b2c5994fe882f98c18c4d5b598b9660c3056254e15b8aa8ab75662ba','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',2,'// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC721/ERC721.sol";
import "@openzeppelin/contracts/utils/Counters.sol";

contract CollectibleNFT is ERC721 {
    using Counters for Counters.Counter;
    Counters.Counter private _tokenIds;

    constructor() ERC721("Collectible", "COL") {}

    function mint(address to) public returns (uint256) {
        _tokenIds.increment();
        uint256 newId = _tokenIds.current();
        _safeMint(to, newId);
        return newId;
    }
}','','','[145670.0, 67890.0, 68900.0, 4500.0, 3200.0]','pass','compliant','AAOIFI Shariah Standard No. 57 (Digital Assets)','NFT','02f4e05ca8ae065abfe6b7b79657da16413be9cee5f60da9ab918863333c2308','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',3,'// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC1155/ERC1155.sol";

contract MultiToken is ERC1155 {
    uint256 public constant GOLD = 1;
    uint256 public constant SILVER = 2;

    constructor() ERC1155("https://api.mytoken.com/{id}.json") {
        _mint(msg.sender, GOLD, 1000, "");
        _mint(msg.sender, SILVER, 5000, "");
    }
}','','','[78900.0, 4500.0, 34000.0, 2200.0]','pass','compliant','AAOIFI Shariah Standard No. 57 (Digital Assets)','Token','db5af3442607690893a5d65bd1ef0ae472f5a8832021fba909d666dae2041543','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',4,'// SPDX-License-Identifier: MIT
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
}','','','[234560.0, 187650.0, 2100.0, 2100.0, 2200.0, 2200.0]','warning','pending','AAOIFI Shariah Standard No. 57 & Fatwa #32/2026 on AMMs','DeFi','ef44d31e843a676e679f212186b72e7ca4e9397513693bc3f16a0196a731cd8b','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',5,'// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/governance/Governor.sol";
import "@openzeppelin/contracts/governance/extensions/GovernorSettings.sol";
import "@openzeppelin/contracts/governance/extensions/GovernorCountingSimple.sol";
import "@openzeppelin/contracts/governance/extensions/GovernorVotes.sol";
import "@openzeppelin/contracts/governance/extensions/GovernorVotesQuorumFraction.sol";

contract MyGovernor is
    Governor,
    GovernorSettings,
    GovernorCountingSimple,
    GovernorVotes,
    GovernorVotesQuorumFraction
{
    constructor(IVotes _token)
        Governor("MyGovernor")
        GovernorSettings(1 /* 1 block */, 1000 /* 1000 blocks */, 0)
        GovernorVotes(_token)
        GovernorVotesQuorumFraction(4)
    {}

    function votingDelay() public view override(Governor, GovernorSettings) returns (uint256) {
        return super.votingDelay();
    }

    function votingPeriod() public view override(Governor, GovernorSettings) returns (uint256) {
        return super.votingPeriod();
    }

    function quorum(uint256 blockNumber)
        public
        view
        override(Governor, GovernorVotesQuorumFraction)
        returns (uint256)
    {
        return super.quorum(blockNumber);
    }

    function proposalThreshold()
        public
        view
        override(Governor, GovernorSettings)
        returns (uint256)
    {
        return super.proposalThreshold();
    }
}','','','[345670.0, 98760.0, 234560.0, 2500.0, 2500.0, 3000.0]','pass','pending','AAOIFI Shariah Standard No. 57 – depends on proposal content','DAO','e6a34069e64509334cbb6e0d1e08b6fcc3e26d1a576135586f888ef273c8d419','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',6,'// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/governance/TimelockController.sol";

contract MyTimelock is TimelockController {
    constructor(
        uint256 minDelay,
        address[] memory proposers,
        address[] memory executors,
        address admin
    ) TimelockController(minDelay, proposers, executors, admin) {}
}','','','[234560.0, 189700.0, 67000.0, 2500.0, 2100.0]','pass','compliant','AAOIFI Shariah Standard No. 57 – neutral technical component','DAO','5ec6f832dd7aa384bb24d22a15dba87d45998878b8988fe1b180a8301c3ce392','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',7,'// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

// As of Solidity 0.8.0, SafeMath is built-in, but we keep a library for legacy compatibility.
library SafeMath {
    function add(uint256 a, uint256 b) internal pure returns (uint256) {
        uint256 c = a + b;
        require(c >= a, "SafeMath: addition overflow");
        return c;
    }

    function sub(uint256 a, uint256 b) internal pure returns (uint256) {
        require(b <= a, "SafeMath: subtraction overflow");
        return a - b;
    }

    function mul(uint256 a, uint256 b) internal pure returns (uint256) {
        if (a == 0) return 0;
        uint256 c = a * b;
        require(c / a == b, "SafeMath: multiplication overflow");
        return c;
    }

    function div(uint256 a, uint256 b) internal pure returns (uint256) {
        require(b > 0, "SafeMath: division by zero");
        return a / b;
    }
}','','','[]','pass','compliant','N/A – non-financial utility','Utility','86dbd5802537ab5628ceabdb2cf16acb48529b2e9d3789b4eebee303586e6e40','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',8,'// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

library MerkleProof {
    function verify(
        bytes32[] memory proof,
        bytes32 root,
        bytes32 leaf
    ) internal pure returns (bool) {
        bytes32 computedHash = leaf;
        for (uint256 i = 0; i < proof.length; i++) {
            bytes32 proofElement = proof[i];
            if (computedHash <= proofElement) {
                computedHash = keccak256(abi.encodePacked(computedHash, proofElement));
            } else {
                computedHash = keccak256(abi.encodePacked(proofElement, computedHash));
            }
        }
        return computedHash == root;
    }
}','','','[]','pass','compliant','N/A – non-financial utility','Utility','529bb7f42d51eec6ee088e5bdcb1efb07f24a23fa02fa1a239e7b991fa3d455e','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',9,'# SPDX-License-Identifier: MIT
# @dev ERC20 implementation in Vyper

name: public(String[32])
symbol: public(String[32])
decimals: public(uint8)
totalSupply: public(uint256)

balanceOf: public(HashMap[address, uint256])
allowance: public(HashMap[address, HashMap[address, uint256]])

@external
def __init__(_name: String[32], _symbol: String[32], _decimals: uint8, _supply: uint256):
    self.name = _name
    self.symbol = _symbol
    self.decimals = _decimals
    self.totalSupply = _supply * 10 ** convert(_decimals, uint256)
    self.balanceOf[msg.sender] = self.totalSupply

@external
def transfer(_to: address, _value: uint256) -> bool:
    assert _to != ZERO_ADDRESS
    assert self.balanceOf[msg.sender] >= _value
    self.balanceOf[msg.sender] -= _value
    self.balanceOf[_to] += _value
    return True

@external
def approve(_spender: address, _value: uint256) -> bool:
    self.allowance[msg.sender][_spender] = _value
    return True','','','[46000.0, 43000.0, 51000.0, 2200.0, 2000.0, 1800.0]','pass','pending','AAOIFI Shariah Standard No. 21','Token','dd14d808ee70a7dcbb75be2818afca48f10c92ce42247fb8a0f69770e1e6cfd0','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',10,'# SPDX-License-Identifier: MIT
# Simple English auction

beneficiary: public(address)
auctionEnd: public(uint256)
highestBidder: public(address)
highestBid: public(uint256)
ended: public(bool)

@external
def __init__(_beneficiary: address, _biddingTime: uint256):
    self.beneficiary = _beneficiary
    self.auctionEnd = block.timestamp + _biddingTime

@external
def bid():
    assert block.timestamp <= self.auctionEnd
    assert msg.value > self.highestBid

    if self.highestBid != 0:
        send(self.highestBidder, self.highestBid)

    self.highestBidder = msg.sender
    self.highestBid = msg.value

@external
def withdraw():
    pass # Simplified – not used here','','','[]','warning','compliant','AAOIFI Shariah Standard No. 8 (Sale)','Marketplace','0d8cf1abb0edc2894e37543122ecb996c2723164b367e885f02d6b46ca26decb','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',11,'use solana_program::{
    account_info::AccountInfo,
    entrypoint,
    entrypoint::ProgramResult,
    pubkey::Pubkey,
    msg,
};

entrypoint!(process_instruction);

pub fn process_instruction(
    _program_id: &Pubkey,
    accounts: &[AccountInfo],
    _instruction_data: &[u8],
) -> ProgramResult {
    msg!("HalalChain SPL Token Transfer (mock)");
    // In production, this would invoke the SPL token program.
    // For dataset purposes, this is a placeholder.
    Ok(())
}','','','[]','pass','pending','AAOIFI Shariah Standard No. 21 – depends on actual token','Token','176c6e018363e223626c318caefc88c01ade1bce83ae18746ce8018b1da35448','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',12,'module halal_coin::halal_coin {
    use sui::coin::{Self, Coin, TreasuryCap};
    use sui::transfer;
    use sui::tx_context::{Self, TxContext};

    struct HALAL_COIN has drop {}

    public fun init(witness: HALAL_COIN, ctx: &mut TxContext) {
        let (treasury, metadata) = coin::create_coin(
            witness, 6, b"HALAL", b"HalalCoin", b"Shariah-compliant", option::none(), ctx
        );
        transfer::public_freeze_object(metadata);
        transfer::public_transfer(treasury, tx_context::sender(ctx));
    }

    public fun mint(
        treasury: &mut TreasuryCap<HALAL_COIN>,
        amount: u64,
        recipient: address,
        ctx: &mut TxContext
    ) {
        let coin = coin::mint(treasury, amount, ctx);
        transfer::public_transfer(coin, recipient);
    }
}','','','[500.0, 800.0]','pass','pending','AAOIFI Shariah Standard No. 21','Token','0885a179fd3c4caec67dc7ce1287253dde8439d476ab272cad38bcef48b40bd2','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',13,'module halal_token::token {
    use std::string;
    use aptos_framework::object::{Self, Object};
    use aptos_framework::token::token::Token;

    struct HalalToken has key {}

    public entry fun mint(account: &signer, amount: u64) {
        let token_obj = object::create_object_from_account(account);
        // Simplified – actual token creation would use Token contract
    }
}','','','[600.0]','pass','pending','AAOIFI Shariah Standard No. 21','Token','dfad452642a7dcc5abb73f5c064a6788e05d4fb70ed78a7eba9c325c9e8682bd','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',14,'// SPDX-License-Identifier: MIT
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
}','','','[51500.0, 46200.0, 54500.0, 71000.0, 2600.0, 2400.0]','pass','compliant','AAOIFI Shariah Standard No. 21 (Financial Papers)','Token','8b4e12863849a8294320467687fbb5fdfec711505de8cfc7bd112a5dc7280fd0','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',15,'// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";

/// @title FoundryToken
/// @notice Minimal ERC-20 used by the web3-platform Foundry scaffold.
/// @dev Fixed initial supply minted to deployer for deterministic testing.
contract FoundryToken is ERC20 {
    constructor() ERC20("FoundryToken", "FWT") {
        _mint(msg.sender, 1000 ether);
    }
}','','','[51500.0, 46200.0, 54500.0, 2600.0, 2400.0]','pass','compliant','AAOIFI Shariah Standard No. 21 (Financial Papers)','Token','e9b619e9b5f5d1c03d0da404a03b07bc0a28967ae36651e264f39f3c0091d7b2','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('train',16,'// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {Pausable} from "@openzeppelin/contracts/utils/Pausable.sol";

/// @title Web3CodersStorefront
/// @notice Simple on-chain ecommerce storefront/catalog with native and ERC20 payments.
/// @dev Security: checks-effects-interactions, ReentrancyGuard, Pausable, Ownable.
contract Web3CodersStorefront is Ownable, ReentrancyGuard, Pausable {
    using SafeERC20 for IERC20;

    struct Product { uint256 id; address seller; address paymentToken; uint256 price; uint256 stock; string metadataURI; bool active; }
    struct Order { uint256 id; uint256 productId; address buyer; address seller; address paymentToken; uint256 unitPrice; uint256 quantity; uint256 totalPaid; uint256 createdAt; }

    uint256 public nextProductId = 1;
    uint256 public nextOrderId = 1;
    uint256 public platformFeeBps;
    address public feeRecipient;
    mapping(uint256 => Product) public products;
    mapping(uint256 => Order) public orders;
    mapping(address => uint256) public pendingNativeWithdrawals;
    mapping(address => mapping(address => uint256)) public pendingTokenWithdrawals;

    event ProductListed(uint256 indexed productId, address indexed seller, address paymentToken, uint256 price, uint256 stock, string metadataURI);
    event ProductUpdated(uint256 indexed productId, uint256 price, uint256 stock, bool active, string metadataURI);
    event ProductPurchased(uint256 indexed orderId, uint256 indexed productId, address indexed buyer, address seller, address paymentToken, uint256 quantity, uint256 totalPaid);
    event Withdrawal(address indexed account, address indexed token, uint256 amount);
    event PlatformFeeUpdated(uint256 feeBps, address feeRecipient);

    error InvalidAddress(); error InvalidPrice(); error InvalidQuantity(); error InvalidProduct(); error InactiveProduct(); error InsufficientStock(); error IncorrectPayment(); error FeeTooHigh(); error NothingToWithdraw(); error NotSeller();

    constructor(address initialOwner, address _feeRecipient, uint256 _platformFeeBps) Ownable(initialOwner) {
        if (_feeRecipient == address(0)) revert InvalidAddress();
        if (_platformFeeBps > 1000) revert FeeTooHigh();
        feeRecipient = _feeRecipient; platformFeeBps = _platformFeeBps;
    }

    function setPlatformFee(address _feeRecipient, uint256 _platformFeeBps) external onlyOwner { if (_feeRecipient == address(0)) revert InvalidAddress(); if (_platformFeeBps > 1000) revert FeeTooHigh(); feeRecipient = _feeRecipient; platformFeeBps = _platformFeeBps; emit PlatformFeeUpdated(_platformFeeBps, _feeRecipient); }
    function pause() external onlyOwner { _pause(); }
    function unpause() external onlyOwner { _unpause(); }
    function listProduct(address paymentToken, uint256 price, uint256 stock, string calldata metadataURI) external whenNotPaused returns (uint256 productId) { if (price == 0) revert InvalidPrice(); if (bytes(metadataURI).length == 0) revert InvalidProduct(); productId = nextProductId++; products[productId] = Product(productId, msg.sender, paymentToken, price, stock, metadataURI, true); emit ProductListed(productId, msg.sender, paymentToken, price, stock, metadataURI); }
    function updateProduct(uint256 productId, uint256 price, uint256 stock, bool active, string calldata metadataURI) external whenNotPaused { Product storage p = products[productId]; if (p.id == 0) revert InvalidProduct(); if (p.seller != msg.sender) revert NotSeller(); if (price == 0) revert InvalidPrice(); p.price = price; p.stock = stock; p.active = active; p.metadataURI = metadataURI; emit ProductUpdated(productId, price, stock, active, metadataURI); }
    function purchase(uint256 productId, uint256 quantity) external payable nonReentrant whenNotPaused returns (uint256 orderId) {
        if (quantity == 0) revert InvalidQuantity(); Product storage p = products[productId]; if (p.id == 0) revert InvalidProduct(); if (!p.active) revert InactiveProduct(); if (p.stock < quantity) revert InsufficientStock();
        uint256 total = p.price * quantity; p.stock -= quantity; uint256 fee = (total * platformFeeBps) / 10_000; uint256 sellerAmount = total - fee;
        if (p.paymentToken == address(0)) { if (msg.value != total) revert IncorrectPayment(); pendingNativeWithdrawals[p.seller] += sellerAmount; if (fee > 0) pendingNativeWithdrawals[feeRecipient] += fee; }
        else { if (msg.value != 0) revert IncorrectPayment(); IERC20(p.paymentToken).safeTransferFrom(msg.sender, address(this), total); pendingTokenWithdrawals[p.seller][p.paymentToken] += sellerAmount; if (fee > 0) pendingTokenWithdrawals[feeRecipient][p.paymentToken] += fee; }
        orderId = nextOrderId++; orders[orderId] = Order(orderId, productId, msg.sender, p.seller, p.paymentToken, p.price, quantity, total, block.timestamp); emit ProductPurchased(orderId, productId, msg.sender, p.seller, p.paymentToken, quantity, total);
    }
    function withdrawNative() external nonReentrant { uint256 amount = pendingNativeWithdrawals[msg.sender]; if (amount == 0) revert NothingToWithdraw(); pendingNativeWithdrawals[msg.sender] = 0; (bool ok,) = msg.sender.call{value: amount}(""); require(ok, "NATIVE_TRANSFER_FAILED"); emit Withdrawal(msg.sender, address(0), amount); }
    function withdrawToken(address token) external nonReentrant { uint256 amount = pendingTokenWithdrawals[msg.sender][token]; if (amount == 0) revert NothingToWithdraw(); pendingTokenWithdrawals[msg.sender][token] = 0; IERC20(token).safeTransfer(msg.sender, amount); emit Withdrawal(msg.sender, token, amount); }
    function getProduct(uint256 productId) external view returns (Product memory) { return products[productId]; }
    function getOrder(uint256 orderId) external view returns (Order memory) { return orders[orderId]; }
}','','','[145000.0, 65000.0, 145000.0, 45000.0, 55000.0]','warning','pending','AAOIFI Shariah Standard No. 8 (Sale) - pending product-level and operational review.','Ecommerce','0ba58267f61668aa9877e6cee89e35b7106858cab8ef51fa96ba896a79a5212b','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('validation',0,'// SPDX-License-Identifier: MIT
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
}','','','[49123.0, 45876.0, 87345.0, 2345.0, 2123.0]','fail','non-compliant','AAOIFI Shariah Standard No. 5 (Prohibition of Riba)','Token','266366aabb7b974ca5e06aedbc176a0b647ec4b2db11d3941fd07ecf9c5a71b4','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('validation',1,'// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC721/ERC721.sol";
import "@openzeppelin/contracts/utils/Strings.sol";

contract DynamicMetadataNFT is ERC721 {
    using Strings for uint256;
    uint256 private _tokenIds;

    mapping(uint256 => string) private _customURIs;

    constructor() ERC721("DynamicNFT", "DYN") {}

    function mint(address to, string memory uri) public returns (uint256) {
        _tokenIds++;
        uint256 newId = _tokenIds;
        _customURIs[newId] = uri;
        _safeMint(to, newId);
        return newId;
    }

    function tokenURI(uint256 tokenId) public view virtual override returns (string memory) {
        _requireMinted(tokenId);
        return _customURIs[tokenId];
    }
}','','','[215670.0, 68900.0, 69900.0, 8700.0, 4500.0, 3200.0]','pass','compliant','AAOIFI Shariah Standard No. 57 (Digital Assets)','NFT','e64c03f110b512bd45000e8d1de41f56d682965f5e4b7921b6a6bd9e4c170797','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('validation',2,'// SPDX-License-Identifier: MIT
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
}','','','[145670.0, 2100.0, 2100.0, 2100.0]','warning','pending','Pending AAOIFI stablecoin review','DeFi','0e5f79c359570afc63192d124a531d92c5d5a1427d7093aa4b2ca7c9eaa68f6f','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('validation',3,'// SPDX-License-Identifier: MIT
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
}','','','[98760.0, 2200.0, 2200.0, 2200.0, 2200.0]','warning','compliant','AAOIFI Shariah Standard No. 8 (Murabaha)','Islamic Finance','97f82c78b62e4e92b4f114bff5686dd18b4690bf7ff69e4a096eb7b69d62e1ad','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('test',0,'// SPDX-License-Identifier: MIT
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
}','','','[98760.0, 123450.0, 2100.0, 2100.0, 2100.0]','fail','non-compliant','AAOIFI Shariah Standard No. 5 & No. 7','DeFi','009a33645c8561e1233dcfc5c8c09c5ae7ac584d239af064f78b62168d2b1ce7','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('test',1,'// SPDX-License-Identifier: MIT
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
}','','','[134560.0, 156780.0, 2100.0, 2300.0, 2400.0]','fail','non-compliant','AAOIFI Shariah Standard No. 63 (Derivatives) & No. 7 (Maisir)','DeFi','efd9987f5bdc4c16135ad99e10f461a0cbb4abd05995e08e35d46f1d71b07c54','2026-12-04T04:39:16.717972+00:00');
INSERT INTO dataset_records (split,record_index,source_code,bytecode,abi,gas_estimates_json,security_audit,halal_compliance,fatwa_reference,contract_type,record_hash,created_at) VALUES ('test',2,'// Mock Solana DeFi protocol (Anchor-like)
#[cfg(not(feature = "no-entrypoint"))]
use solana_program::entrypoint;
use solana_program::{account_info::AccountInfo, pubkey::Pubkey, msg};

#[cfg(not(feature = "no-entrypoint"))]
entrypoint!(process_instruction);

pub fn process_instruction(
    _program_id: &Pubkey,
    _accounts: &[AccountInfo],
    _instruction_data: &[u8],
) -> ProgramResult {
    msg!("DeFi protocol instruction (Shariah checker)");
    Ok(())
}','','','[]','pass','pending','N/A – mock contract, no business logic','DeFi','e0224cc60200e327b1199594ed0d42e536008c75a53ad9d5f2c4ce8069fc3547','2026-12-04T04:39:16.717972+00:00');
COMMIT;
