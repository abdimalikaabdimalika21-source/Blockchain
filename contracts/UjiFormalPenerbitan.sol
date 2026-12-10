
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract UjiFormalPenerbitan {
    uint256 private nextTokenId = 1;

    mapping(string => bool) public sudahTerdaftar;

    function inputIjazah(string memory nomor)
        external
        returns (uint256)
    {
        require(bytes(nomor).length > 0, "Nomor wajib diisi");
        require(!sudahTerdaftar[nomor], "Nomor sudah terdaftar");

        uint256 tokenId = nextTokenId;
        nextTokenId++;

        sudahTerdaftar[nomor] = true;

        assert(nextTokenId == tokenId + 1);
        assert(sudahTerdaftar[nomor]);

        return tokenId;
    }
}
