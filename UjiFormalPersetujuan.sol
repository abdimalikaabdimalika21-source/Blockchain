
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract UjiFormalPersetujuan {

    mapping(address => bool) public isValidator;
    mapping(address => bool) public hasApproved;

    uint256 public jumlahPersetujuan;

    uint256 public constant totalValidatorDibutuhkan = 3;

    bool public sudahValid;

    constructor(
        address _univ,
        address _akademik,
        address _admin
    ) {
        isValidator[_univ] = true;
        isValidator[_akademik] = true;
        isValidator[_admin] = true;
    }

    function setujuiIjazah() external {

        require(
            isValidator[msg.sender],
            "Bukan validator"
        );

        require(
            hasApproved[msg.sender] == false,
            "Sudah menyetujui"
        );

        require(
            sudahValid == false,
            "Ijazah sudah sah"
        );

        // Menyimpan jumlah persetujuan sebelumnya.
        uint256 jumlahSebelumnya = jumlahPersetujuan;

        // Memproses persetujuan.
        hasApproved[msg.sender] = true;
        jumlahPersetujuan += 1;

        // INVARIAN 1:
        // Jumlah persetujuan bertambah tepat satu.
        assert(
            jumlahPersetujuan == jumlahSebelumnya + 1
        );

        // Mengesahkan setelah mencapai tiga persetujuan.
        if (
            jumlahPersetujuan >= totalValidatorDibutuhkan
        ) {
            sudahValid = true;
        }

        // INVARIAN 2:
        // Ijazah sah hanya jika persetujuan mencapai batas.
        assert(
            sudahValid == false ||
            jumlahPersetujuan >= totalValidatorDibutuhkan
        );
    }
}
