
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// #experimental SMTChecker
//pragma experimental SMTChecker;

import "@openzeppelin/contracts/token/ERC721/extensions/ERC721URIStorage.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

contract WaktuBlockchain {

    function ambilWaktu() public view returns (uint256) {
        return block.timestamp;
    }
}

contract VerifikasiIjazah is ERC721URIStorage, ReentrancyGuard {

    // ==========================================
    // VARIABLE
    // ==========================================

    struct Ijazah {
        uint256 tokenId;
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

    // Token ID otomatis
    uint256 private nextTokenId = 1;

    // Nomor ijazah -> data ijazah
    mapping(string => Ijazah) public daftarIjazah;

    // Token ID -> nomor ijazah
    mapping(uint256 => string) public nomorByTokenId;

    // Validator Proof of Authority
    mapping(address => bool) public isValidator;
    mapping(string => mapping(address => bool)) public hasApproved;

    // Minimal validator yang dibutuhkan
    uint256 public constant totalValidatorDibutuhkan = 3;

    // ==========================================
    // EVENTS
    // ==========================================

    event IjazahDitambahkan(
        string nomorIjazah,
        string nama,
        uint256 tokenId
    );

    event PersetujuanMasuk(
        string nomorIjazah,
        address indexed validator
    );

    event IjazahSah(
        string nomorIjazah,
        uint256 tokenId
    );

    // ==========================================
    // MODIFIER
    // ==========================================

    modifier hanyaValidator() {
        require(
            isValidator[msg.sender],
            "Akses ditolak: Bukan Validator"
        );
        _;
    }

    // ==========================================
    // CONSTRUCTOR
    // ==========================================

    constructor(
        address univ,
        address akademik,
        address admin
    )
        ERC721("Ijazah Digital", "IJAZAH")
    {
        require(univ != address(0), "Alamat universitas tidak valid");
        require(akademik != address(0), "Alamat akademik tidak valid");
        require(admin != address(0), "Alamat admin tidak valid");

        require(
            univ != akademik &&
            univ != admin &&
            akademik != admin,
            "Alamat validator harus berbeda"
        );

        isValidator[univ] = true;
        isValidator[akademik] = true;
        isValidator[admin] = true;
    }

    // ==========================================
    // 1. MINT NFT (INTERNAL)
    // ==========================================

    function mint(
        address to,
        uint256 tokenId,
        string memory metadataURI
    )
        internal
    {
        _safeMint(to, tokenId);
        _setTokenURI(tokenId, metadataURI);
    }

    // ==========================================
    // 2. INPUT DATA IJAZAH + MINT NFT
    // ==========================================

    function inputDataIjazah(
        string memory nomor,
        string memory nim,
        string memory nama,
        string memory prodi,
        string memory universitas,
        string memory tahun,
        string memory penerbit,
        string memory metadataURI
    )
        external
        hanyaValidator
        nonReentrant
        returns (uint256)
    {
        require(
            bytes(nomor).length > 0,
            "Nomor ijazah wajib diisi"
        );

        require(
            bytes(daftarIjazah[nomor].nomorIjazah).length == 0,
            "Nomor ijazah sudah terdaftar"
        );

        require(
            toBytes(metadataURI).length > 0,
            "Metadata URI wajib diisi"
        );

        // Ambil Token ID
        uint256 tokenId = nextTokenId;
        nextTokenId++;

        // Simpan data ijazah
        Ijazah storage ij = daftarIjazah[nomor];

        ij.tokenId = tokenId;
        ij.nomorIjazah = nomor;
        ij.nim = nim;
        ij.nama = nama;
        ij.prodi = prodi;
        ij.universitas = universitas;
        ij.tahunLulus = tahun;
        ij.penerbit = penerbit;
        ij.jumlahPersetujuan = 0;
        ij.sudahValid = false;

        nomorByTokenId[tokenId] = nomor;

        emit IjazahDitambahkan(nomor, nama, tokenId);

        // Membuat NFT
        mint(msg.sender, tokenId, metadataURI);

        return tokenId;
    }

    // ==========================================
    // 3. KONSENSUS PROOF OF AUTHORITY
    // ==========================================

    function setujuiIjazah(string memory nomor)
        external
        hanyaValidator
    {
        require(
            bytes(daftarIjazah[nomor].nomorIjazah).length != 0,
            "Data tidak ditemukan"
        );

        require(
            !hasApproved[nomor][msg.sender],
            "Anda sudah menyetujui data ini"
        );

        require(
            !daftarIjazah[nomor].sudahValid,
            "Ijazah sudah disahkan"
        );

        // Simpan jumlah persetujuan sebelumnya
        uint256 jumlahPersetujuanSebelumnya =
            daftarIjazah[nomor].jumlahPersetujuan;

        // Catat persetujuan validator
        hasApproved[nomor][msg.sender] = true;

        daftarIjazah[nomor].jumlahPersetujuan += 1;

        // INVARIAN 1:
        // Persetujuan berhasil menambah jumlah tepat satu.
        assert(
            daftarIjazah[nomor].jumlahPersetujuan ==
            jumlahPersetujuanSebelumnya + 1
        );

        emit PersetujuanMasuk(nomor, msg.sender);

        // Periksa batas minimal validator
        if (
            daftarIjazah[nomor].jumlahPersetujuan >=
            totalValidatorDibutuhkan
        ) {
            daftarIjazah[nomor].sudahValid = true;

            emit IjazahSah(
                nomor,
                daftarIjazah[nomor].tokenId
            );
        }

        // INVARIAN 2:
        // Ijazah sah hanya jika persetujuan memenuhi batas.
        assert(
            !daftarIjazah[nomor].sudahValid ||
            daftarIjazah[nomor].jumlahPersetujuan >=
            totalValidatorDibutuhkan
        );
    }

    // ==========================================
    // 4. MENCARI / VERIFIKASI IJAZAH
    // ==========================================

    function cekIjazah(string memory nomor)
        external
        view
        returns (Ijazah memory)
    {
        return daftarIjazah[nomor];
    }

    // Pencarian berdasarkan Token ID
    function cekIjazahByTokenId(uint256 tokenId)
        external
        view
        returns (Ijazah memory)
    {
        require(
            _ownerOf(tokenId) != address(0),
            "NFT tidak ditemukan"
        );

        return daftarIjazah[nomorByTokenId[tokenId]];
    }

    // ==========================================
    // 5. MELIHAT PEMILIK NFT
    // ==========================================

    function getOwner(uint256 tokenId)
        public
        view
        returns (address)
    {
        require(
            _ownerOf(tokenId) != address(0),
            "NFT tidak ditemukan"
        );

        return ownerOf(tokenId);
    }

    // ==========================================
    // 6. FUNGSI PEMBANTU
    // ==========================================

    function toBytes(string memory value)
        private
        pure
        returns (bytes memory)
    {
        return bytes(value);
    }
}
