// SPDX-License-Identifier: MIT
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
}