import uuid

import pandas as pd
import streamlit as st

from ijazah_client import (
    DEFAULT_RPC, EXPECTED_CHAIN_ID, IjazahClient, friendly_error, short,
)

st.set_page_config(page_title="Verifikasi Ijazah Blockchain", page_icon="🎓", layout="centered")

# ============================================================
# Jembatan MetaMask (Streamlit Custom Components v2)
# - Tombol Connect Wallet -> membaca alamat dan chain ID dari MetaMask
# - Mengirim transaksi lewat MetaMask (eth_sendTransaction) bila diminta Python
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
#mm-info { font-size: 0.9rem; word-break: break-all; }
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

  // Permintaan transaksi dari Python (hanya diproses satu kali per id)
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

bridge = None
try:
    bridge = st.components.v2.component("metamask_bridge", html=BRIDGE_HTML, css=BRIDGE_CSS, js=BRIDGE_JS)
except AttributeError:
    bridge = None  # versi Streamlit lama: gunakan mode Akun Hardhat


# ============================================================
# Sidebar: pengaturan
# ============================================================
with st.sidebar:
    st.header("Pengaturan")
    rpc_url = st.text_input("RPC URL", value=DEFAULT_RPC)
    mode = st.radio(
        "Cara menandatangani transaksi",
        ["MetaMask (wallet terhubung)", "Akun Hardhat (mode demo)"],
        index=1,
        help="Mode demo memakai akun uji milik node Hardhat sehingga tidak perlu klik konfirmasi di MetaMask.",
    )
    st.caption("Node lokal: `npx hardhat node`. Kontrak: `npx hardhat run scripts/deploy.js --network localhost`.")

client = IjazahClient(rpc_url)
connected = client.is_connected()
contract_ok, contract_msg = (client.load_contract() if connected else (False, "Node Hardhat belum berjalan. Jalankan di terminal lain: npx hardhat node"))

st.title("🎓 Verifikasi Ijazah Blockchain")
st.caption("Hardhat · MetaMask · Streamlit · ERC-721 · Proof of Authority")

# ============================================================
# 1. Status blockchain lokal
# ============================================================
st.header("1. Status Blockchain Lokal")
if connected:
    st.success("Blockchain Hardhat berhasil dihubungkan.")
    c1, c2 = st.columns(2)
    c1.metric("Chain ID RPC", client.chain_id())
    c2.metric("Block Terbaru", client.block_number())
    st.code(rpc_url)
    if contract_ok:
        st.success(f"Kontrak VerifikasiIjazah aktif di {client.address}")
    else:
        st.warning(contract_msg)
else:
    st.error(contract_msg)
    st.stop()

# ============================================================
# 2. Hubungkan MetaMask
# ============================================================
st.divider()
st.header("2. Hubungkan MetaMask")
mm_address, mm_chain = "", 0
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
    mm_address = mm.address or ""
    mm_chain = int(mm.chain_id or 0)
    # Hasil transaksi dari MetaMask (hanya muncul sekali setelah dikonfirmasi/ditolak)
    if mm.tx:
        res = mm.tx
        label = (pending or {}).get("label", "Transaksi")
        st.session_state["pending_tx"] = None
        if res.get("error"):
            st.session_state["last_result"] = {"ok": False, "label": label, "error": res["error"]}
        else:
            try:
                st.session_state["last_result"] = {"ok": True, "label": label, "data": client.wait_receipt(res["hash"])}
            except Exception as e:  # noqa: BLE001
                st.session_state["last_result"] = {"ok": False, "label": label, "error": friendly_error(e)}
else:
    st.info("Versi Streamlit ini belum mendukung `st.components.v2`. Upgrade Streamlit atau gunakan mode Akun Hardhat.")

# ============================================================
# 3. Informasi wallet
# ============================================================
st.divider()
st.header("3. Informasi Wallet")
if mm_address:
    st.success("Wallet berhasil terhubung.")
    st.caption("Alamat wallet")
    st.code(mm_address)
    w1, w2 = st.columns(2)
    try:
        w1.metric("Saldo (ETH)", f"{client.balance_eth(mm_address):,.4f}")
    except Exception:  # noqa: BLE001
        w1.metric("Saldo (ETH)", "-")
    w2.metric("Chain ID MetaMask", mm_chain)
    st.write("Peran di kontrak: **" + client.role_label(mm_address) + "**")
    if mm_chain != client.chain_id():
        st.warning("Jaringan MetaMask berbeda dengan jaringan RPC Python. Pilih jaringan Hardhat Local (Chain ID 31337) pada MetaMask.")
else:
    st.info("Belum ada wallet MetaMask yang terhubung. Klik Connect Wallet di bagian 2, atau gunakan mode Akun Hardhat.")

if not contract_ok:
    st.stop()

# ============================================================
# 4. Penandatangan transaksi
# ============================================================
st.divider()
st.header("4. Fitur Verifikasi Ijazah")

accounts = client.accounts()
labels = {a: f"#{i}  {short(a)}  –  {client.role_label(a)}" for i, a in enumerate(accounts[:10])}
use_metamask = mode.startswith("MetaMask")

if use_metamask:
    sender = mm_address
    if sender:
        st.caption(f"Penanda tangan: wallet MetaMask {short(sender)}")
    else:
        st.warning("Mode MetaMask dipilih tetapi wallet belum terhubung.")
else:
    sender = st.selectbox("Penanda tangan (akun Hardhat)", list(labels.keys()), format_func=lambda a: labels[a])
    try:
        st.caption(f"Saldo akun ini: {client.balance_eth(sender):,.4f} ETH")
    except Exception:  # noqa: BLE001
        pass

result_slot = st.empty()


def submit(fn_name, args, label):
    """Kirim transaksi lewat mode yang dipilih."""
    if use_metamask:
        if not sender:
            st.session_state["last_result"] = {"ok": False, "label": label, "error": "Hubungkan MetaMask dulu (bagian 2)."}
            return
        if mm_chain != client.chain_id():
            st.session_state["last_result"] = {"ok": False, "label": label,
                                               "error": "Jaringan MetaMask belum Hardhat Local (Chain ID 31337)."}
            return
        try:
            data = client.calldata(fn_name, args)
        except Exception as e:  # noqa: BLE001
            st.session_state["last_result"] = {"ok": False, "label": label, "error": friendly_error(e)}
            return
        st.session_state["pending_tx"] = {"id": uuid.uuid4().hex, "from": sender, "to": client.address, "data": data, "label": label}
        st.session_state["last_result"] = {"ok": None, "label": label}
        st.rerun()
    else:
        try:
            st.session_state["last_result"] = {"ok": True, "label": label, "data": client.send(fn_name, args, sender)}
        except Exception as e:  # noqa: BLE001
            st.session_state["last_result"] = {"ok": False, "label": label, "error": friendly_error(e)}


tab_input, tab_setuju, tab_cek, tab_transfer, tab_riwayat = st.tabs(
    ["Input Ijazah", "Setujui Ijazah", "Verifikasi", "Transfer NFT", "Riwayat"]
)

with tab_input:
    st.caption("Hanya validator yang boleh. Membuat data ijazah sekaligus mencetak NFT-nya.")
    with st.form("form_input"):
        nomor = st.text_input("Nomor ijazah", value="IJZ/2026/001")
        col_a, col_b = st.columns(2)
        nim = col_a.text_input("NIM", value="20210001")
        nama = col_b.text_input("Nama", value="Ahmad Fauzi")
        prodi = col_a.text_input("Program studi", value="Teknik Informatika")
        tahun = col_b.text_input("Tahun lulus", value="2026")
        univ = st.text_input("Universitas", value="UIN Siber Syekh Nurjati Cirebon")
        penerbit = st.text_input("Penerbit", value="UIN Siber Syekh Nurjati Cirebon")
        uri = st.text_input("Metadata URI (alamat metadata NFT)", value="ipfs://contoh-metadata-ijazah-001")
        if st.form_submit_button("Simpan ijazah dan cetak NFT"):
            submit("inputDataIjazah", [nomor, nim, nama, prodi, univ, tahun, penerbit, uri], "inputDataIjazah")

with tab_setuju:
    st.caption("Ijazah menjadi sah setelah 3 validator berbeda menyetujui.")
    with st.form("form_setuju"):
        nomor_s = st.text_input("Nomor ijazah yang disetujui", value="IJZ/2026/001")
        if st.form_submit_button("Setujui"):
            submit("setujuiIjazah", [nomor_s], "setujuiIjazah")

with tab_cek:
    st.caption("Boleh dipakai siapa saja, tanpa biaya transaksi.")
    with st.form("form_cek"):
        cari = st.radio("Cari berdasarkan", ["Nomor ijazah", "Token ID"], horizontal=True)
        kunci = st.text_input("Nomor ijazah atau Token ID", value="IJZ/2026/001")
        cek = st.form_submit_button("Cek")
    if cek:
        try:
            if cari == "Token ID":
                data = client.cek_by_token(int(kunci))
            else:
                data = client.cek_ijazah(kunci)
            if not data["ada"]:
                st.warning("Ijazah dengan nomor itu tidak terdaftar.")
            else:
                if data["sudahValid"]:
                    st.success("IJAZAH SAH ✅ (disetujui 3 validator)")
                else:
                    st.warning(f"BELUM SAH ⏳ ({data['jumlahPersetujuan']} dari 3 persetujuan)")
                tampil = {k: data[k] for k in ["tokenId", "nomorIjazah", "nim", "nama", "prodi", "universitas", "tahunLulus", "penerbit"]}
                st.table(pd.DataFrame({"Data": tampil.keys(), "Isi": [str(v) for v in tampil.values()]}).set_index("Data"))
                tid = data["tokenId"]
                st.write("Pemilik NFT:", client.get_owner(tid))
                st.write("Metadata NFT:", client.token_uri(tid))
                st.write("Persetujuan validator:")
                for addr, nama_v in client.validator_labels().items():
                    st.write(f"- {nama_v}: " + ("✅ sudah" if client.has_approved(data["nomorIjazah"], addr) else "⬜ belum"))
        except ValueError:
            st.error("Token ID harus berupa angka.")
        except Exception as e:  # noqa: BLE001
            st.error(friendly_error(e))

with tab_transfer:
    st.caption("Memindahkan NFT ke wallet lain. Hanya pemilik NFT (atau yang diberi izin) yang berhasil.")
    with st.form("form_transfer"):
        token_id = st.number_input("Token ID", min_value=1, value=1, step=1)
        pilihan = st.selectbox("Penerima", list(labels.keys()) + ["Alamat lain..."],
                               format_func=lambda a: labels.get(a, a))
        alamat_lain = st.text_input("Alamat penerima (isi jika memilih 'Alamat lain...')", value="")
        if st.form_submit_button("Transfer NFT"):
            tujuan = alamat_lain.strip() if pilihan == "Alamat lain..." else pilihan
            try:
                pemilik = client.get_owner(int(token_id))
                submit("transferFrom", [pemilik, tujuan, int(token_id)], "transferFrom")
            except Exception as e:  # noqa: BLE001
                st.session_state["last_result"] = {"ok": False, "label": "transferFrom", "error": friendly_error(e)}

with tab_riwayat:
    st.caption("Semua event yang tercatat di blockchain lokal.")
    if st.button("Muat riwayat"):
        rows = client.history()
        if rows:
            st.dataframe(pd.DataFrame(rows).drop(columns=["urut"]), hide_index=True)
        else:
            st.info("Belum ada event.")

# ============================================================
# Hasil transaksi terakhir (diisi di slot di atas tab)
# ============================================================
last = st.session_state.get("last_result")
with result_slot.container():
    if last:
        if last["ok"] is None:
            st.info(f"{last['label']}: menunggu konfirmasi di MetaMask...")
        elif last["ok"]:
            d = last["data"]
            st.success(f"{last['label']} berhasil di blok {d['block']} (gas {d['gas']:,}).")
            if d["events"]:
                st.write("Event yang tercatat:")
                for ev in d["events"]:
                    detail = ", ".join(f"{k}={v}" for k, v in ev.items() if k != "event")
                    st.write(f"- **{ev['event']}**: {detail}")
            st.caption("Hash transaksi: " + d["hash"])
        else:
            st.error(f"{last['label']} ditolak: {last['error']}")
