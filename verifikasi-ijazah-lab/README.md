# Verifikasi Ijazah Blockchain – Modul 09 (Hardhat, MetaMask, Streamlit)

Pengembangan project `VerifikasiIjazah.sol` (ERC-721 + Proof of Authority 3 validator) agar bisa
di-deploy ke blockchain lokal Hardhat, dihubungkan ke MetaMask, dan dipakai lewat tampilan Streamlit.

## Isi folder

| File | Fungsi |
|---|---|
| `contracts/VerifikasiIjazah.sol` | Smart contract (tidak diubah dari Modul 06) |
| `hardhat.config.js` | Konfigurasi Hardhat sesuai modul (Solidity 0.8.28, evm cancun, optimizer, jaringan localhost 31337) |
| `scripts/deploy.js` | Deploy kontrak. Tiga akun pertama Hardhat otomatis menjadi validator (universitas, akademik, admin). Hasilnya disimpan di `deployment.json` |
| `ijazah_client.py` | Logika koneksi ke blockchain (web3.py): baca data, kirim transaksi, terjemahkan pesan error |
| `app.py` | Tampilan Streamlit (frontend) |
| `requirements.txt` | Dependensi Python |

## Langkah menjalankan (mengikuti nomor di modul)

1. **Cek software (modul 1–2):** `node --version`, `npm --version`, `python --version`.
2. **Folder project (3):** `mkdir verifikasi-ijazah-lab`, `cd verifikasi-ijazah-lab`, `npm init -y`.
3. **Install Hardhat (4):** `npm install --save-dev hardhat@hh2`, lalu `npx hardhat` dan pilih *Create a JavaScript project*.
   Setelah selesai, hapus contoh bawaan: `contracts/Lock.sol`, `ignition/modules/Lock.js`, `test/Lock.js`.
4. **Salin file (5):** timpa `hardhat.config.js`, taruh `contracts/VerifikasiIjazah.sol` dan `scripts/deploy.js`.
   Salin juga `app.py`, `ijazah_client.py`, `requirements.txt` ke folder utama.
5. **OpenZeppelin (6):** `npm install @openzeppelin/contracts`
6. **Compile (7):** `npx hardhat clean` lalu `npx hardhat compile`
7. **Blockchain lokal (8)** di terminal 1 (jangan ditutup): `npx hardhat node`
8. **Deploy (9–10)** di terminal 2 (folder yang sama): `npx hardhat run scripts/deploy.js --network localhost`
   Setiap kali node di-restart, kontrak harus di-deploy ulang.
9. **MetaMask (11–13):** tambah jaringan (nama bebas, misalnya Hardhat Local, RPC `http://127.0.0.1:8545`,
   Chain ID `31337`, simbol `ETH`), pilih jaringan itu, lalu impor akun uji memakai *Private Key* dari output `npx hardhat node`.
   Untuk memakai MetaMask sebagai validator, impor Account #0, #1, #2. Akun #3 dipakai sebagai wallet lulusan.
   Kunci ini diketahui publik: jangan kirim uang sungguhan ke akun-akun itu.
10. **Python (14–16):** `python -m venv .venv`, aktifkan (`source .venv/bin/activate` atau `.venv\Scripts\Activate.ps1`),
    lalu `python -m pip install -r requirements.txt`
11. **Jalankan (17–18):** `streamlit run app.py`, buka alamat yang tampil, lalu klik *Connect Wallet*.

## Rancangan frontend (tugas modul nomor 19)

| Bagian layar | Isi | Fungsi kontrak |
|---|---|---|
| 1. Status Blockchain Lokal | Chain ID RPC, block terbaru, status kontrak | – |
| 2. Hubungkan MetaMask | Tombol Connect Wallet | – |
| 3. Informasi Wallet | Alamat, saldo ETH, Chain ID MetaMask, peran (validator atau bukan), peringatan jaringan salah | `isValidator` |
| 4. Tab *Input Ijazah* | Formulir 8 isian | `inputDataIjazah` |
| 4. Tab *Setujui Ijazah* | Nomor ijazah, tombol Setujui | `setujuiIjazah` |
| 4. Tab *Verifikasi* | Cari lewat nomor atau Token ID; status SAH/BELUM SAH, pemilik NFT, metadata, persetujuan tiap validator | `cekIjazah`, `cekIjazahByTokenId`, `getOwner`, `tokenURI`, `hasApproved` |
| 4. Tab *Transfer NFT* | Token ID dan penerima | `transferFrom` |
| 4. Tab *Riwayat* | Daftar event di blockchain | event kontrak |

Sidebar memiliki dua mode penandatangan:
- **Akun Hardhat (mode demo):** transaksi dikirim langsung memakai akun uji node, tanpa popup. Cocok untuk latihan dan demo cepat.
- **MetaMask:** transaksi muncul sebagai popup konfirmasi di MetaMask.

## Skenario uji (sama dengan skenario UTS)

1. **Berhasil:** tab *Input Ijazah* (akun #0), lalu tab *Verifikasi*.
2. **Perubahan:** tab *Setujui Ijazah* dari akun #0, #1, #2 sampai SAH; lalu tab *Transfer NFT* ke akun #3.
3. **Gagal:** input dari akun #3 (bukan validator), nomor ijazah dikosongkan, nomor ganda, setujui dua kali, transfer dari akun yang bukan pemilik.

## Yang sudah dan belum diuji

Diuji (versi: Hardhat 2.29.1, OpenZeppelin 5.6.1, solc 0.8.28, web3.py 8.0.0, Streamlit 1.66.1):
- Kontrak lolos compile dengan pengaturan di `hardhat.config.js` (dikompilasi memakai solc-js 0.8.28 dengan setting yang sama).
- `deploy.js` berjalan di node Hardhat sungguhan dan menulis `deployment.json`.
- Seluruh fungsi kontrak lewat `ijazah_client.py`, termasuk 10 kasus gagal, dan tampilan `app.py` pada mode Akun Hardhat.

Belum diuji (butuh browser dengan ekstensi MetaMask):
- Tombol Connect Wallet dan transaksi lewat popup MetaMask. Logika JavaScript-nya hanya diuji dengan MetaMask tiruan.
- Perintah `npx hardhat compile` asli (kompiler tidak dapat diunduh di lingkungan pengujian) dan Python 3.14.

Contoh `app.py` dari dosen di Google Classroom tidak tersedia, jadi `app.py` ini dibuat sendiri mengikuti deskripsi modul.

## Masalah umum

| Gejala | Penyebab dan solusi |
|---|---|
| "Node Hardhat belum berjalan" | Jalankan `npx hardhat node` di terminal lain |
| "Tidak ada kontrak di alamat tersebut" | Node di-restart; deploy ulang |
| "Jaringan MetaMask berbeda dengan jaringan RPC Python" | Pilih jaringan Hardhat Local (Chain ID 31337) di MetaMask |
| Transaksi MetaMask gagal "nonce too high" setelah restart node | MetaMask > Pengaturan > Lanjutan > Hapus data aktivitas (reset akun) |
| Pesan `has no attribute 'v2'` | Streamlit terlalu lama: `python -m pip install -U streamlit` |
