"""Logika koneksi blockchain (web3.py) untuk project Verifikasi Ijazah.

File ini tidak berisi tampilan. Tampilan ada di app.py (Streamlit).
"""
import hashlib
import json
import re
from pathlib import Path

from web3 import Web3
from web3.logs import DISCARD

BASE_DIR = Path(__file__).resolve().parent
ARTIFACT_PATH = BASE_DIR / "artifacts" / "contracts" / "VerifikasiIjazah.sol" / "VerifikasiIjazah.json"
DEPLOYMENT_PATH = BASE_DIR / "deployment.json"

DEFAULT_RPC = "https://ethereum-sepolia-rpc.publicnode.com"
EXPECTED_CHAIN_ID = 11155111

ABI_PATH = BASE_DIR / "abi.json"

CONTRACT_ADDRESS = "0xFd39e1eF0D84Ac95AFeD037976B9d6f23C7006A5"

IJAZAH_FIELDS = [
    "tokenId", "nomorIjazah", "nim", "nama", "prodi", "universitas",
    "tahunLulus", "penerbit", "jumlahPersetujuan", "sudahValid",
]
EVENT_NAMES = ["IjazahDitambahkan", "PersetujuanMasuk", "IjazahSah", "Transfer"]

# Pesan error bawaan OpenZeppelin (custom error) diterjemahkan agar mudah dipahami
CUSTOM_ERRORS = {
    "ERC721InsufficientApproval": "Ditolak: akun ini bukan pemilik NFT dan tidak punya izin untuk memindahkannya.",
    "ERC721IncorrectOwner": "Ditolak: alamat pengirim (from) bukan pemilik NFT yang sebenarnya.",
    "ERC721NonexistentToken": "NFT tidak ditemukan.",
    "ERC721InvalidReceiver": "Ditolak: alamat penerima tidak valid.",
    "ERC721InvalidSender": "Ditolak: pengirim tidak valid.",
    "ERC721InvalidOwner": "Ditolak: alamat pemilik tidak valid.",
}


def sha256_hex(data: bytes) -> str:
    """Hash SHA-256 dokumen (hex 64 karakter)."""
    return hashlib.sha256(data).hexdigest()


def hash_from_uri(uri):
    """Ambil hash dokumen dari tokenURI berformat 'sha256:<hex>'. Kosong jika formatnya lain."""
    uri = (uri or "").strip().lower()
    return uri[len("sha256:"):] if uri.startswith("sha256:") else ""


def short(addr):
    return f"{addr[:6]}...{addr[-4:]}" if addr else "-"


# Hardhat kadang hanya menampilkan "unrecognized custom error (return data: 0x...)".
# 4 byte pertama itu (selector) dicocokkan dengan daftar error OpenZeppelin di bawah.
_CUSTOM_SIGNATURES = {
    "ERC721InsufficientApproval": "ERC721InsufficientApproval(address,uint256)",
    "ERC721IncorrectOwner": "ERC721IncorrectOwner(address,uint256,address)",
    "ERC721NonexistentToken": "ERC721NonexistentToken(uint256)",
    "ERC721InvalidReceiver": "ERC721InvalidReceiver(address)",
    "ERC721InvalidSender": "ERC721InvalidSender(address)",
    "ERC721InvalidOwner": "ERC721InvalidOwner(address)",
}
_SELECTORS = {Web3.keccak(text=sig)[:4].hex().replace("0x", ""): name for name, sig in _CUSTOM_SIGNATURES.items()}


def friendly_error(exc):
    """Ambil alasan penolakan (revert) dari error web3 dan jadikan kalimat singkat."""
    text = str(exc)
    for name, msg in CUSTOM_ERRORS.items():
        if name in text:
            return msg
    m = re.search(r"return data: 0x([0-9a-fA-F]{8})", text)
    if m and m.group(1).lower() in _SELECTORS:
        return CUSTOM_ERRORS[_SELECTORS[m.group(1).lower()]]
    patterns = [
        r"reverted with reason string '([^']*)'",
        r"execution reverted: ([^\n\"']+)",
        r"revert(?:ed)?:? ([^\n\"']+)",
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            return m.group(1).strip()
    return text.splitlines()[0][:300]


class IjazahClient:
    def __init__(self, rpc_url=DEFAULT_RPC):
        self.rpc_url = rpc_url
        self.w3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": 8}))
        self.contract = None
        self.address = None
        self.deployment = {}

    # ---------- status jaringan ----------
    def is_connected(self):
        try:
            return bool(self.w3.is_connected())
        except Exception:
            return False

    def chain_id(self):
        return self.w3.eth.chain_id

    def block_number(self):
        return self.w3.eth.block_number

    def accounts(self):
        return list(self.w3.eth.accounts)

    def balance_eth(self, addr):
        wei = self.w3.eth.get_balance(Web3.to_checksum_address(addr))
        return float(Web3.from_wei(wei, "ether"))

    # ---------- memuat kontrak ----------
    def load_contract(self):
        if not ABI_PATH.exists():
            return False, "File abi.json belum ditemukan."

        if not self.is_connected():
            return False, "Gagal terhubung ke jaringan Sepolia."

        try:
            actual_chain = self.chain_id()

            if actual_chain != EXPECTED_CHAIN_ID:
                return False, (
                    f"Jaringan salah. Diharapkan Sepolia "
                    f"(11155111), tetapi RPC menggunakan {actual_chain}."
                )

            self.deployment = {}

            if DEPLOYMENT_PATH.exists():
                self.deployment = json.loads(
                    DEPLOYMENT_PATH.read_text(encoding="utf-8")
                )

            self.address = Web3.to_checksum_address(CONTRACT_ADDRESS)

            if len(self.w3.eth.get_code(self.address)) == 0:
                return False, "Kontrak tidak ditemukan pada jaringan Sepolia."

            abi = json.loads(ABI_PATH.read_text(encoding="utf-8"))

            self.contract = self.w3.eth.contract(
                address=self.address,
                abi=abi
            )

            return True, "Kontrak Sepolia berhasil terhubung."

        except Exception as exc:
            return False, f"Gagal memuat kontrak: {exc}"

    def validator_labels(self):
        v = self.deployment.get("validators", {})
        names = {"universitas": "Validator Universitas", "akademik": "Validator Akademik", "admin": "Validator Admin"}
        return {Web3.to_checksum_address(a): names[k] for k, a in v.items() if k in names}

    def role_label(self, addr):
        return self.validator_labels().get(Web3.to_checksum_address(addr), "Akun biasa")

    # ---------- membaca data (tombol biru) ----------
    @staticmethod
    def _to_dict(values):
        d = dict(zip(IJAZAH_FIELDS, values))
        d["ada"] = bool(d["nomorIjazah"])
        return d

    def cek_ijazah(self, nomor):
        return self._to_dict(self.contract.functions.cekIjazah(nomor).call())

    def cek_by_token(self, token_id):
        return self._to_dict(self.contract.functions.cekIjazahByTokenId(int(token_id)).call())

    def get_owner(self, token_id):
        return self.contract.functions.getOwner(int(token_id)).call()

    def token_uri(self, token_id):
        return self.contract.functions.tokenURI(int(token_id)).call()

    def balance_of(self, addr):
        return self.contract.functions.balanceOf(Web3.to_checksum_address(addr)).call()

    def is_validator(self, addr):
        return self.contract.functions.isValidator(Web3.to_checksum_address(addr)).call()

    def has_approved(self, nomor, addr):
        return self.contract.functions.hasApproved(nomor, Web3.to_checksum_address(addr)).call()

    # ---------- mengubah data (tombol oranye) ----------
    def calldata(self, fn_name, args):
        """Data transaksi yang akan ditandatangani di MetaMask."""
        return self.contract.encode_abi(fn_name, args=list(args))

    def describe_receipt(self, receipt):
        events = []
        for name in EVENT_NAMES:
            for ev in getattr(self.contract.events, name)().process_receipt(receipt, errors=DISCARD):
                args = {k: (v.hex() if isinstance(v, (bytes, bytearray)) else v) for k, v in dict(ev["args"]).items()}
                events.append({"event": ev["event"], **args})
        return {
            "hash": receipt["transactionHash"].hex() if hasattr(receipt["transactionHash"], "hex") else str(receipt["transactionHash"]),
            "block": receipt["blockNumber"],
            "gas": receipt["gasUsed"],
            "berhasil": receipt["status"] == 1,
            "events": events,
        }

    def wait_receipt(self, tx_hash, timeout=60):
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=timeout)
        return self.describe_receipt(receipt)

    def send(self, fn_name, args, sender):
        """Kirim transaksi memakai akun Hardhat (mode demo, tanpa MetaMask)."""
        fn = getattr(self.contract.functions, fn_name)(*args)
        tx_hash = fn.transact({"from": Web3.to_checksum_address(sender)})
        return self.wait_receipt(tx_hash)

    # ---------- daftar & pencarian (semua data dibaca dari kontrak) ----------
    def list_all(self):
        """Baca seluruh ijazah: loop Token ID 1..N lewat nomorByTokenId (kontrak tidak punya fungsi daftar)."""
        rows, token_id = [], 1
        while True:
            nomor = self.contract.functions.nomorByTokenId(token_id).call()
            if not nomor:
                break
            d = self.cek_ijazah(nomor)
            d["tokenURI"] = self.token_uri(token_id)
            d["hashDokumen"] = hash_from_uri(d["tokenURI"])
            rows.append(d)
            token_id += 1
        return rows

    def find_by_hash(self, doc_hash):
        doc_hash = (doc_hash or "").strip().lower()
        return next((r for r in self.list_all() if doc_hash and r["hashDokumen"] == doc_hash), None)

    def penerbit_address(self, token_id):
        """Alamat wallet penerbit = pengirim mint (Transfer dari alamat 0x0). Cadangan: pemilik NFT saat ini."""
        try:
            zero = "0x" + "00" * 20
            logs = self.contract.events.Transfer().get_logs(
                from_block=0, argument_filters={"from": zero, "tokenId": int(token_id)})
            if logs:
                return self.w3.eth.get_transaction(logs[0]["transactionHash"])["from"]
        except Exception:  # noqa: BLE001
            pass
        return self.get_owner(token_id)

    # ---------- riwayat ----------
    def history(self):
        rows = []
        for name in EVENT_NAMES:
            ev = getattr(self.contract.events, name)()
            for log in ev.get_logs(from_block=0):
                args = {k: (v.hex() if isinstance(v, (bytes, bytearray)) else v) for k, v in dict(log["args"]).items()}
                rows.append({"blok": log["blockNumber"], "urut": log["logIndex"], "event": name,
                             "detail": ", ".join(f"{k}={v}" for k, v in args.items())})
        rows.sort(key=lambda r: (r["blok"], r["urut"]))
        return rows
