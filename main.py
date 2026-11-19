from blockchain import Blockchain
from poa import proof_of_authority


print("=" * 50)
print("     VERIFIKASI IJAZAH BERBASIS BLOCKCHAIN")
print("          KONSENSUS PROOF OF AUTHORITY")
print("=" * 50)


# Membuat blockchain
blockchain = Blockchain()


# Data ijazah
ijazah = {
    "nomor_ijazah": "IJZ-001",
    "nama": "Ahmad Fauzan",
    "nim": "123456789",
    "prodi": "Informatika",
    "universitas": "Universitas Teknologi Indonesia",
    "tahun_lulus": 2026
}


# Authority yang menerbitkan ijazah
authority = "Universitas"


print("\n[1] PROSES VALIDASI AUTHORITY")
print("Authority :", authority)


if proof_of_authority(authority):

    print("Status    : Authority terdaftar")
    print("Keterangan: Pihak memiliki kewenangan.")


    # Menambahkan ijazah ke blockchain
    block = blockchain.add_ijazah(
        ijazah,
        authority
    )


    print("\n[2] IJAZAH BERHASIL DITAMBAHKAN")
    print("Index     :", block.index)
    print("Authority :", block.authority)
    print("Hash      :", block.hash)


else:

    print("Status    : Ditolak")
    print("Keterangan: Authority tidak terdaftar.")


# ==============================
# VERIFIKASI IJAZAH
# ==============================

print("\n[3] VERIFIKASI IJAZAH")

nomor_cari = input(
    "Masukkan nomor ijazah: "
)


hasil = blockchain.verify_ijazah(
    nomor_cari
)


if hasil:

    print("\n✓ IJAZAH DITEMUKAN")

    print("Nomor Ijazah :", hasil.data["nomor_ijazah"])
    print("Nama         :", hasil.data["nama"])
    print("NIM          :", hasil.data["nim"])
    print("Prodi        :", hasil.data["prodi"])
    print("Universitas  :", hasil.data["universitas"])
    print("Tahun Lulus  :", hasil.data["tahun_lulus"])
    print("Authority    :", hasil.authority)

else:

    print("\n✗ IJAZAH TIDAK DITEMUKAN")


# ==============================
# VALIDASI BLOCKCHAIN
# ==============================

print("\n[4] VALIDASI BLOCKCHAIN")

if blockchain.is_valid():

    print("Blockchain valid : True")

else:

    print("Blockchain valid : False")


print("\n" + "=" * 50)
print("Program selesai.")
print("=" * 50)