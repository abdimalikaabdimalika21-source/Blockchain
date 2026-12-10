import streamlit as st

import common
from ijazah_client import friendly_error, short

ctx = common.get_ctx()
ctx.need_contract()
c = ctx.client


def gagal(label, pesan):
    """Simpan hasil gagal agar tampil lewat common.show_result()."""
    st.session_state["last_result"] = {"ok": False, "label": label, "error": pesan}


st.title("🛡️ Persetujuan & Transfer")
tab_setuju, tab_transfer = st.tabs(["Setujui ijazah (validator)", "Transfer NFT"])

rows = c.list_all()

# ---------------------------------------------------------------- Setujui
with tab_setuju:
    st.caption("Fungsi kontrak: `setujuiIjazah`. Ijazah sah setelah 3 validator berbeda menyetujui.")
    pending = [r for r in rows if not r["sudahValid"]]
    if not pending:
        st.info("Tidak ada ijazah yang menunggu persetujuan.")
    else:
        label_by_nomor = {r["nomorIjazah"]: f"{r['nomorIjazah']} - {r['nama']} ({r['jumlahPersetujuan']}/3)"
                          for r in pending}
        with st.form("form_setuju"):
            pilih = st.selectbox("Ijazah", list(label_by_nomor), format_func=label_by_nomor.get)
            ok = st.form_submit_button("Setujui", type="primary")
        if ok:
            if not ctx.sender:
                gagal("Setujui ijazah", "Belum ada penanda tangan. Hubungkan MetaMask atau pilih akun Hardhat.")
            elif not c.is_validator(ctx.sender):
                gagal("Setujui ijazah", f"Akun aktif ({short(ctx.sender)}) bukan validator. "
                                        "Ganti ke Account #0, #1, atau #2.")
            elif c.has_approved(pilih, ctx.sender):
                gagal("Setujui ijazah", "Akun ini sudah menyetujui ijazah tersebut. Ganti ke validator lain.")
            else:
                common.submit(ctx, "setujuiIjazah", [pilih], "Setujui ijazah")

# ---------------------------------------------------------------- Transfer
with tab_transfer:
    st.caption("Fungsi kontrak: `transferFrom`. Hanya pemilik NFT yang berhasil, jadi akun aktif "
               "harus sama dengan pemilik token.")
    if not rows:
        st.info("Belum ada ijazah (NFT) yang bisa ditransfer.")
    else:
        owners = {r["tokenId"]: c.get_owner(r["tokenId"]) for r in rows}
        token_label = {r["tokenId"]: f"Token {r['tokenId']} - {r['nomorIjazah']} - {r['nama']} "
                                     f"(pemilik: {short(owners[r['tokenId']])})" for r in rows}
        accounts = c.accounts()[:10]
        with st.form("form_transfer"):
            token_id = st.selectbox("Ijazah (NFT)", list(token_label), format_func=token_label.get)
            pilihan = st.selectbox("Penerima", accounts + ["Alamat lain..."],
                                   format_func=lambda a: a if a == "Alamat lain..."
                                   else f"{short(a)} - {c.role_label(a)}")
            lain = st.text_input("Alamat penerima (jika memilih 'Alamat lain...')")
            go = st.form_submit_button("Transfer NFT", type="primary")
        if go:
            owner = owners[token_id]
            tujuan = lain.strip() if pilihan == "Alamat lain..." else pilihan
            if not (tujuan.startswith("0x") and len(tujuan) == 42):
                gagal("Transfer NFT", "Alamat penerima harus berformat 0x + 40 karakter hex.")
            elif tujuan.lower() == owner.lower():
                gagal("Transfer NFT", "Penerima sama dengan pemilik saat ini.")
            elif not ctx.sender or ctx.sender.lower() != owner.lower():
                gagal("Transfer NFT", f"Hanya pemilik NFT yang bisa mentransfer. Pemilik token {token_id}: "
                                      f"{owner}. Ganti akun aktif ke alamat tersebut.")
            else:
                try:
                    common.submit(ctx, "transferFrom", [owner, tujuan, int(token_id)], "Transfer NFT")
                except Exception as e:  # noqa: BLE001
                    gagal("Transfer NFT", friendly_error(e))

common.show_result()
