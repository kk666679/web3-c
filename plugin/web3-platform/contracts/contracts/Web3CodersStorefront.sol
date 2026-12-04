// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {Pausable} from "@openzeppelin/contracts/utils/Pausable.sol";

/// @title Web3CodersStorefront
/// @notice Simple on-chain ecommerce storefront/catalog with native and ERC20 payments.
/// @dev Security: checks-effects-interactions, ReentrancyGuard, Pausable, Ownable.
///      No off-chain trust is implied; metadata URIs should be content-addressed where possible.
contract Web3CodersStorefront is Ownable, ReentrancyGuard, Pausable {
    using SafeERC20 for IERC20;

    struct Product {
        uint256 id;
        address seller;
        address paymentToken; // address(0) for native coin
        uint256 price;        // smallest unit (wei or token decimals)
        uint256 stock;
        string metadataURI;   // IPFS/HTTPS metadata
        bool active;
    }

    struct Order {
        uint256 id;
        uint256 productId;
        address buyer;
        address seller;
        address paymentToken;
        uint256 unitPrice;
        uint256 quantity;
        uint256 totalPaid;
        uint256 createdAt;
    }

    uint256 public nextProductId = 1;
    uint256 public nextOrderId = 1;
    uint256 public platformFeeBps; // optional fee, capped
    address public feeRecipient;

    mapping(uint256 => Product) public products;
    mapping(uint256 => Order) public orders;
    mapping(address => uint256) public pendingNativeWithdrawals;
    mapping(address => mapping(address => uint256)) public pendingTokenWithdrawals; // seller => token => amount

    event ProductListed(uint256 indexed productId, address indexed seller, address paymentToken, uint256 price, uint256 stock, string metadataURI);
    event ProductUpdated(uint256 indexed productId, uint256 price, uint256 stock, bool active, string metadataURI);
    event ProductPurchased(uint256 indexed orderId, uint256 indexed productId, address indexed buyer, address seller, address paymentToken, uint256 quantity, uint256 totalPaid);
    event Withdrawal(address indexed account, address indexed token, uint256 amount);
    event PlatformFeeUpdated(uint256 feeBps, address feeRecipient);

    error InvalidAddress();
    error InvalidPrice();
    error InvalidQuantity();
    error InvalidProduct();
    error InactiveProduct();
    error InsufficientStock();
    error IncorrectPayment();
    error FeeTooHigh();
    error NothingToWithdraw();
    error NotSeller();

    constructor(address initialOwner, address _feeRecipient, uint256 _platformFeeBps) Ownable(initialOwner) {
        if (_feeRecipient == address(0)) revert InvalidAddress();
        if (_platformFeeBps > 1000) revert FeeTooHigh(); // max 10%
        feeRecipient = _feeRecipient;
        platformFeeBps = _platformFeeBps;
    }

    function setPlatformFee(address _feeRecipient, uint256 _platformFeeBps) external onlyOwner {
        if (_feeRecipient == address(0)) revert InvalidAddress();
        if (_platformFeeBps > 1000) revert FeeTooHigh();
        feeRecipient = _feeRecipient;
        platformFeeBps = _platformFeeBps;
        emit PlatformFeeUpdated(_platformFeeBps, _feeRecipient);
    }

    function pause() external onlyOwner { _pause(); }
    function unpause() external onlyOwner { _unpause(); }

    function listProduct(address paymentToken, uint256 price, uint256 stock, string calldata metadataURI) external whenNotPaused returns (uint256 productId) {
        if (price == 0) revert InvalidPrice();
        if (bytes(metadataURI).length == 0) revert InvalidProduct();
        productId = nextProductId++;
        products[productId] = Product({
            id: productId,
            seller: msg.sender,
            paymentToken: paymentToken,
            price: price,
            stock: stock,
            metadataURI: metadataURI,
            active: true
        });
        emit ProductListed(productId, msg.sender, paymentToken, price, stock, metadataURI);
    }

    function updateProduct(uint256 productId, uint256 price, uint256 stock, bool active, string calldata metadataURI) external whenNotPaused {
        Product storage p = products[productId];
        if (p.id == 0) revert InvalidProduct();
        if (p.seller != msg.sender) revert NotSeller();
        if (price == 0) revert InvalidPrice();
        p.price = price;
        p.stock = stock;
        p.active = active;
        p.metadataURI = metadataURI;
        emit ProductUpdated(productId, price, stock, active, metadataURI);
    }

    function purchase(uint256 productId, uint256 quantity) external payable nonReentrant whenNotPaused returns (uint256 orderId) {
        if (quantity == 0) revert InvalidQuantity();
        Product storage p = products[productId];
        if (p.id == 0) revert InvalidProduct();
        if (!p.active) revert InactiveProduct();
        if (p.stock < quantity) revert InsufficientStock();

        uint256 total = p.price * quantity;
        p.stock -= quantity; // effects before interactions

        uint256 fee = (total * platformFeeBps) / 10_000;
        uint256 sellerAmount = total - fee;

        if (p.paymentToken == address(0)) {
            if (msg.value != total) revert IncorrectPayment();
            pendingNativeWithdrawals[p.seller] += sellerAmount;
            if (fee > 0) pendingNativeWithdrawals[feeRecipient] += fee;
        } else {
            if (msg.value != 0) revert IncorrectPayment();
            IERC20(p.paymentToken).safeTransferFrom(msg.sender, address(this), total);
            pendingTokenWithdrawals[p.seller][p.paymentToken] += sellerAmount;
            if (fee > 0) pendingTokenWithdrawals[feeRecipient][p.paymentToken] += fee;
        }

        orderId = nextOrderId++;
        orders[orderId] = Order({
            id: orderId,
            productId: productId,
            buyer: msg.sender,
            seller: p.seller,
            paymentToken: p.paymentToken,
            unitPrice: p.price,
            quantity: quantity,
            totalPaid: total,
            createdAt: block.timestamp
        });

        emit ProductPurchased(orderId, productId, msg.sender, p.seller, p.paymentToken, quantity, total);
    }

    function withdrawNative() external nonReentrant {
        uint256 amount = pendingNativeWithdrawals[msg.sender];
        if (amount == 0) revert NothingToWithdraw();
        pendingNativeWithdrawals[msg.sender] = 0;
        (bool ok, ) = msg.sender.call{value: amount}("");
        require(ok, "NATIVE_TRANSFER_FAILED");
        emit Withdrawal(msg.sender, address(0), amount);
    }

    function withdrawToken(address token) external nonReentrant {
        uint256 amount = pendingTokenWithdrawals[msg.sender][token];
        if (amount == 0) revert NothingToWithdraw();
        pendingTokenWithdrawals[msg.sender][token] = 0;
        IERC20(token).safeTransfer(msg.sender, amount);
        emit Withdrawal(msg.sender, token, amount);
    }

    function getProduct(uint256 productId) external view returns (Product memory) {
        return products[productId];
    }

    function getOrder(uint256 orderId) external view returns (Order memory) {
        return orders[orderId];
    }
}