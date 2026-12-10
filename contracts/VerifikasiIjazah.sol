// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC721/extensions/ERC721URIStorage.sol";

contract WaktuBlockchain {

    function ambilWaktu() public view returns (uint256) {
        return block.timestamp;
    }
}

contract VerifikasiIjazah is ERC721URIStorage {

    // ==========================================
    // VARIABLE
    // ==========================================

    struct Ijazah {
        uint256 tokenId;            // <-- BARU: terhubung ke NFT
        string nomorIjazah;
        string nim;
        string nama;
        string prodi;
        string universitas;
        string tahunLulus;
        string penerbit;
        uint256 jumlahPersetujuan;
        bool sudahValid;
    }

    // Token ID otomatis (mint pertama = 1, kedua = 2, dst)
    uint256 private nextTokenId = 1;

    // Nomor ijazah -> data ijazah
    mapping(string => Ijazah) public daftarIjazah;

    // Token ID -> nomor ijazah (supaya bisa cari data lewat tokenId)
    mapping(uint256 => string) public nomorByTokenId;

    // Proof of Authority
    mapping(address => bool) public isValidator;
    mapping(string => mapping(address => bool)) public hasApproved;

    uint256 public totalValidatorDibutuhkan = 3;

    // ==========================================
    // EVENTS
    // ==========================================
    event IjazahDitambahkan(string nomorIjazah, string nama, uint256 tokenId);
    event PersetujuanMasuk(string nomorIjazah, address validator);
    event IjazahSah(string nomorIjazah, uint256 tokenId);

    // ==========================================
    // MODIFIER
    // ==========================================
    modifier hanyaValidator() {
        require(isValidator[msg.sender] == true, "Akses ditolak: Bukan Validator");
        _;
    }

    // ==========================================
    // CONSTRUCTOR (ERC-721 + validator)
    // ==========================================
    constructor(address _univ, address _akademik, address _admin)
        ERC721("Ijazah Digital", "IJAZAH")
    {
        isValidator[_univ] = true;
        isValidator[_akademik] = true;
        isValidator[_admin] = true;
    }

    // ==========================================
    // 1. MINT NFT (internal)
    // ==========================================
    function mint(
        address to,
        uint256 tokenId,
        string memory metadataURI
    )
        internal
    {
        // Membuat NFT
        _safeMint(to, tokenId);

        // Menyimpan metadata NFT
        _setTokenURI(tokenId, metadataURI);
    }

    // ==========================================
    // 2. MENAMBAHKAN DATA IJAZAH + MINT NFT
    // ==========================================
    function inputDataIjazah(
        string memory _nomor, string memory _nim, string memory _nama,
        string memory _prodi, string memory _universitas, string memory _tahun,
        string memory _penerbit, string memory _metadataURI
    ) external hanyaValidator returns (uint256) {

        // Validasi
        require(bytes(_nomor).length > 0, "Nomor ijazah wajib diisi");
        require(bytes(daftarIjazah[_nomor].nomorIjazah).length == 0, "Nomor ijazah sudah terdaftar");

        // Ambil Token ID, lalu siapkan Token ID berikutnya
        uint256 tokenId = nextTokenId;
        nextTokenId++;

        // Simpan data ijazah (pakai storage pointer agar tidak "stack too deep")
        Ijazah storage ij = daftarIjazah[_nomor];
        ij.tokenId = tokenId;
        ij.nomorIjazah = _nomor;
        ij.nim = _nim;
        ij.nama = _nama;
        ij.prodi = _prodi;
        ij.universitas = _universitas;
        ij.tahunLulus = _tahun;
        ij.penerbit = _penerbit;
        ij.jumlahPersetujuan = 0;
        ij.sudahValid = false;

        nomorByTokenId[tokenId] = _nomor;

        emit IjazahDitambahkan(_nomor, _nama, tokenId);

        // MINT NFT (dilakukan terakhir, setelah state tersimpan)
        mint(msg.sender, tokenId, _metadataURI);

        return tokenId;
    }

    // ==========================================
    // 3. KONSENSUS PROOF OF AUTHORITY
    // ==========================================
    function setujuiIjazah(string memory _nomor) external hanyaValidator {
        require(bytes(daftarIjazah[_nomor].nomorIjazah).length != 0, "Data tidak ditemukan");
        require(hasApproved[_nomor][msg.sender] == false, "Anda sudah menyetujui data ini");
        require(daftarIjazah[_nomor].sudahValid == false, "Ijazah sudah disahkan");

        // Simpan jumlah persetujuan sebelum perubahan untuk diperiksa SMTChecker.
        uint256 jumlahPersetujuanSebelumnya = daftarIjazah[_nomor].jumlahPersetujuan;

        hasApproved[_nomor][msg.sender] = true;
        daftarIjazah[_nomor].jumlahPersetujuan += 1;

        // INVARIAN 1:
        // Setiap persetujuan yang berhasil harus menambah jumlah persetujuan tepat satu.
        assert(
            daftarIjazah[_nomor].jumlahPersetujuan == jumlahPersetujuanSebelumnya + 1
        );

        emit PersetujuanMasuk(_nomor, msg.sender);

        if (daftarIjazah[_nomor].jumlahPersetujuan >= totalValidatorDibutuhkan) {
            daftarIjazah[_nomor].sudahValid = true;
            emit IjazahSah(_nomor, daftarIjazah[_nomor].tokenId);
        }

        // INVARIAN 2:
        // Ijazah hanya boleh berstatus sah jika persetujuan memenuhi batas validator.
        assert(
            daftarIjazah[_nomor].sudahValid == false ||
            daftarIjazah[_nomor].jumlahPersetujuan >= totalValidatorDibutuhkan
        );
    }

    // ==========================================
    // 4. MENCARI / VERIFIKASI IJAZAH
    // ==========================================
    function cekIjazah(string memory _nomor) external view returns (Ijazah memory) {
        return daftarIjazah[_nomor];
    }

    // Cari data ijazah lewat Token ID
    function cekIjazahByTokenId(uint256 tokenId) external view returns (Ijazah memory) {
        require(_ownerOf(tokenId) != address(0), "NFT tidak ditemukan");
        return daftarIjazah[nomorByTokenId[tokenId]];
    }

    // ==========================================
    // 5. MELIHAT PEMILIK NFT
    // ==========================================
    function getOwner(uint256 tokenId) public view returns (address) {
        require(_ownerOf(tokenId) != address(0), "NFT tidak ditemukan");
        return ownerOf(tokenId);
    }
}
