"""Bagian yang dipakai bersama semua halaman: koneksi, sidebar, MetaMask, pengiriman transaksi."""
import io
import re
import uuid
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import quote

import streamlit as st

from ijazah_client import DEFAULT_RPC, IjazahClient, friendly_error, short

# ============================================================
# Jembatan MetaMask (Streamlit Custom Components v2)
# ============================================================
BRIDGE_HTML = """
<div class="mm">
  <button id="mm-connect" type="button">Connect Wallet</button>
  <div id="mm-info">Memeriksa MetaMask...</div>
</div>
"""
BRIDGE_CSS = """
.mm { display:flex; flex-direction:column; gap:0.5rem; font-family: var(--st-font); color: var(--st-text-color); }
#mm-connect { background: var(--st-primary-color); color: #fff; border: none; border-radius: 0.5rem;
              padding: 0.5rem 1rem; cursor: pointer; width: fit-content; font-weight: 600; }
#mm-connect:disabled { opacity: 0.5; cursor: not-allowed; }
#mm-info { font-size: 0.85rem; word-break: break-all; }
"""
BRIDGE_JS = """
export default function ({ parentElement, data, setStateValue, setTriggerValue }) {
  const eth = window.ethereum;
  const btn = parentElement.querySelector("#mm-connect");
  const info = parentElement.querySelector("#mm-info");
  const mm = (parentElement.__mm = parentElement.__mm || { address: undefined, chainId: undefined, lastTx: null });

  if (!eth) {
    btn.disabled = true;
    info.textContent = "MetaMask tidak terdeteksi di browser ini. Pasang ekstensi MetaMask lalu muat ulang halaman.";
    return;
  }

  const publish = (accounts, chainHex) => {
    const address = accounts && accounts.length ? accounts[0] : "";
    const chainId = chainHex ? parseInt(chainHex, 16) : 0;
    if (mm.address !== address) { mm.address = address; setStateValue("address", address); }
    if (mm.chainId !== chainId) { mm.chainId = chainId; setStateValue("chain_id", chainId); }
    info.textContent = address ? "Terhubung: " + address : "Belum terhubung ke MetaMask";
    btn.textContent = address ? "Wallet Terhubung" : "Connect Wallet";
  };
  const read = async () => {
    try {
      const accounts = await eth.request({ method: "eth_accounts" });
      const chainHex = await eth.request({ method: "eth_chainId" });
      publish(accounts, chainHex);
    } catch (err) { info.textContent = "Gagal membaca MetaMask: " + (err && err.message ? err.message : err); }
  };

  btn.onclick = async () => {
    try {
      const accounts = await eth.request({ method: "eth_requestAccounts" });
      const chainHex = await eth.request({ method: "eth_chainId" });
      publish(accounts, chainHex);
    } catch (err) { info.textContent = "Koneksi dibatalkan: " + (err && err.message ? err.message : err); }
  };

  const onAccounts = () => read();
  const onChain = () => read();
  eth.on("accountsChanged", onAccounts);
  eth.on("chainChanged", onChain);
  read();

  const tx = data && data.tx;
  if (tx && tx.id && tx.id !== mm.lastTx) {
    mm.lastTx = tx.id;
    eth.request({ method: "eth_sendTransaction", params: [{ from: tx.from, to: tx.to, data: tx.data }] })
      .then((hash) => setTriggerValue("tx", { id: tx.id, hash: hash }))
      .catch((err) => setTriggerValue("tx", { id: tx.id, error: (err && (err.message || err.reason)) || String(err) }));
  }

  return () => {
    eth.removeListener("accountsChanged", onAccounts);
    eth.removeListener("chainChanged", onChain);
  };
}
"""

try:
    bridge = st.components.v2.component("metamask_bridge", html=BRIDGE_HTML, css=BRIDGE_CSS, js=BRIDGE_JS)
except AttributeError:
    bridge = None  # Streamlit lama: pakai mode Akun Hardhat


# ============================================================
# Konteks bersama
# ============================================================
@dataclass
class Ctx:
    client: IjazahClient
    connected: bool
    contract_ok: bool
    msg: str
    rpc_url: str
    base_url: str
    use_metamask: bool
    sender: str
    mm_address: str
    mm_chain: int

    def need_contract(self):
        """Hentikan halaman bila node/kontrak belum siap."""
        if not (self.connected and self.contract_ok):
            st.error(self.msg)
            st.stop()


def get_ctx() -> Ctx:
    return st.session_state["_ctx"]


@st.cache_resource
def verification_counter():
    """Penghitung total verifikasi (kontrak tidak mencatatnya karena cekIjazah adalah fungsi view)."""
    return {"n": 0}


def log_tx(label, ok, data=None, error=None):
    log = st.session_state.setdefault("tx_log", [])
    log.insert(0, {
        "Waktu": datetime.now().strftime("%H:%M:%S"),
        "Aksi": label,
        "Status": "Berhasil" if ok else "Ditolak",
        "Blok": data["block"] if data else "-",
        "Gas": data["gas"] if data else "-",
        "Hash": data["hash"] if data else (error or "")[:80],
    })


def bootstrap() -> Ctx:
    """Sidebar (pengaturan, MetaMask, penanda tangan) + koneksi ke kontrak. Dijalankan di setiap rerun."""
    with st.sidebar:
        st.subheader("Pengaturan")
        rpc_url = st.secrets.get("SEPOLIA_RPC_URL", DEFAULT_RPC)
        base_url = st.text_input("Alamat aplikasi (untuk QR Code)", value="http://localhost:8501").rstrip("/")
        mode = st.radio(
            "Cara menandatangani transaksi",
            ["MetaMask (Sepolia)"],
            index=0,
            help="Transaksi ditandatangani menggunakan MetaMask pada jaringan Sepolia.",
        )

    client = IjazahClient(rpc_url)
    connected = client.is_connected()
    if connected:
        contract_ok, msg = client.load_contract()
    else:
       contract_ok, msg = False, "Gagal terhubung ke RPC Sepolia. Periksa koneksi dan konfigurasi RPC."

    mm_address, mm_chain = "", 0
    with st.sidebar:
        st.subheader("Wallet")
        if bridge is not None:
            pending = st.session_state.get("pending_tx")
            mm = bridge(
                data={"tx": pending},
                default={"address": "", "chain_id": 0},
                key="mm_bridge",
                on_address_change=lambda: None,
                on_chain_id_change=lambda: None,
                on_tx_change=lambda: None,
            )
            mm_address, mm_chain = mm.address or "", int(mm.chain_id or 0)
            if mm.tx and contract_ok:
                res = mm.tx
                label = (pending or {}).get("label", "Transaksi")
                st.session_state["pending_tx"] = None
                if res.get("error"):
                    st.session_state["last_result"] = {"ok": False, "label": label, "error": res["error"]}
                    log_tx(label, False, error=res["error"])
                else:
                    try:
                        data = client.wait_receipt(res["hash"])
                        st.session_state["last_result"] = {"ok": True, "label": label, "data": data}
                        log_tx(label, True, data)
                    except Exception as e:  # noqa: BLE001
                        st.session_state["last_result"] = {"ok": False, "label": label, "error": friendly_error(e)}
                        log_tx(label, False, error=friendly_error(e))
        else:
           st.error(
                "Komponen MetaMask tidak tersedia. "
                "Upgrade Streamlit ke versi terbaru sebelum melanjutkan."
            )

        use_metamask = mode.startswith("MetaMask")
        if use_metamask:
            sender = mm_address
            st.caption(f"Penanda tangan: {short(sender)}" if sender else "Wallet belum terhubung.")
        else:
            accounts = client.accounts()[:10] if connected else []
            if accounts and contract_ok:
                fmt = lambda a: f"#{accounts.index(a)} {short(a)} - {client.role_label(a)}"  # noqa: E731
                sender = st.selectbox("Penanda tangan (akun Hardhat)", accounts, format_func=fmt)
            else:
                sender = ""
                st.caption("Tidak ada akun (node/kontrak belum siap).")

    ctx = Ctx(client, connected, contract_ok, msg, rpc_url, base_url, use_metamask, sender, mm_address, mm_chain)
    st.session_state["_ctx"] = ctx
    return ctx


# ============================================================
# Transaksi
# ============================================================
def submit(ctx: Ctx, fn_name, args, label):
    """Kirim transaksi lewat mode yang dipilih. Hasilnya ditampilkan oleh show_result()."""
    fail = lambda err: st.session_state.update(last_result={"ok": False, "label": label, "error": err})  # noqa: E731
    if not ctx.sender:
        fail("Wallet MetaMask belum terhubung. Silakan hubungkan MetaMask terlebih dahulu.")
        return
    if ctx.use_metamask:
        if ctx.mm_chain != 11155111:
            fail("MetaMask harus menggunakan jaringan Ethereum Sepolia (Chain ID 11155111).")
            return
        try:
            data = ctx.client.calldata(fn_name, args)
        except Exception as e:  # noqa: BLE001
            fail(friendly_error(e))
            return
        st.session_state["pending_tx"] = {"id": uuid.uuid4().hex, "from": ctx.sender,
                                          "to": ctx.client.address, "data": data, "label": label}
        st.session_state["last_result"] = {"ok": None, "label": label}
        st.rerun()
    else:
        try:
            data = ctx.client.send(fn_name, args, ctx.sender)
            st.session_state["last_result"] = {"ok": True, "label": label, "data": data}
            log_tx(label, True, data)
        except Exception as e:  # noqa: BLE001
            fail(friendly_error(e))
            log_tx(label, False, error=friendly_error(e))


def show_result():
    """Status transaksi terakhir: menunggu konfirmasi / berhasil / gagal, plus hash yang bisa disalin."""
    last = st.session_state.get("last_result")
    if not last:
        return
    if last["ok"] is None:
        st.info(f"⏳ {last['label']}: menunggu konfirmasi di MetaMask...")
    elif last["ok"]:
        d = last["data"]
        st.success(f"✅ {last['label']} berhasil di blok {d['block']} (gas {d['gas']:,}).")
        for ev in d["events"]:
            detail = ", ".join(f"{k}={v}" for k, v in ev.items() if k != "event")
            st.write(f"- **{ev['event']}**: {detail}")
        st.caption("Hash transaksi (klik ikon di kanan untuk menyalin)")
        st.code(d["hash"], language=None)
    else:
        st.error(f"❌ {last['label']} ditolak: {last['error']}")


# ============================================================
# Pembantu tampilan & validasi
# ============================================================
def status_label(d):
    return "SAH" if d["sudahValid"] else f"Menunggu ({d['jumlahPersetujuan']}/3)"


def verify_url(ctx: Ctx, nomor):
    return f"{ctx.base_url}/verifikasi?nomor={quote(nomor, safe='')}"


def qr_png(text):
    """QR Code sebagai PNG (bytes). None bila library qrcode belum terpasang."""
    try:
        import qrcode
    except ImportError:
        return None
    buf = io.BytesIO()
    qrcode.make(text).save(buf, format="PNG")
    return buf.getvalue()


def validate_ijazah(nomor, nim, nama, prodi, univ, tahun, penerbit, doc_hash):
    """Daftar pesan kesalahan (kosong = valid)."""
    errs = []
    if not nomor.strip():
        errs.append("Nomor ijazah wajib diisi.")
    elif len(nomor.strip()) > 64:
        errs.append("Nomor ijazah maksimal 64 karakter.")
    if not re.fullmatch(r"\d{5,20}", nim.strip()):
        errs.append("NIM harus berupa angka (5-20 digit).")
    if len(nama.strip()) < 3:
        errs.append("Nama lulusan minimal 3 karakter.")
    if not prodi.strip():
        errs.append("Program studi wajib diisi.")
    if not univ.strip():
        errs.append("Universitas wajib diisi.")
    if not penerbit.strip():
        errs.append("Penerbit wajib diisi.")
    if not re.fullmatch(r"(19|20)\d{2}", tahun.strip()) or int(tahun) > datetime.now().year + 1:
        errs.append("Tahun lulus harus 4 digit angka yang masuk akal (mis. 2026).")
    if not re.fullmatch(r"[0-9a-f]{64}", doc_hash.strip().lower()):
        errs.append("Hash dokumen harus 64 karakter hex (SHA-256). Unggah PDF agar dihitung otomatis.")
    return errs
