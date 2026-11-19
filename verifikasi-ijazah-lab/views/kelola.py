import streamlit as st

import common
from ijazah_client import friendly_error, short

ctx = common.get_ctx()
ctx.need_contract()
c = ctx.client

st.title("🛡️ Persetujuan & Transfer")
tab_setuju, tab_transfer = st.tabs(["Setujui ijazah (validator)", "Transfer NFT"])

with tab_setuju:
    st.caption("Fungsi kontrak: `setujuiIjazah`. Ijazah sah setelah 3 validator berbeda menyetujui.")
    pending = [r for r in c.list_all() if not r["sudahValid"]]
    if not pending:
        st.info("Tidak ada ijazah yang menunggu persetujuan.")
    else:
        with st.form("form_setuju"):
            pilih = st.selectbox("Ijazah", [r["nomorIjazah"] for r in pending],
                                 format_func=lambda n: next(f"{r['nomorIjazah']} - {r['nama']} "
                                                            f"({r['jumlahPersetujuan']}/3)" for r in pending if r["nomorIjazah"] == n))
            ok = st.form_submit_button("Setujui", type="primary")
        if ok:
            if ctx.sender and c.has_approved(pilih, ctx.sender):
                st.session_state["last_result"] = {"ok": False, "label": "Setujui ijazah",
                                                   "error": "Akun ini sudah menyetujui ijazah tersebut."}
            else:
                common.submit(ctx, "setujuiIjazah", [pilih], "Setujui ijazah")

with tab_transfer:
    st.caption("Fungsi kontrak: `transferFrom`. Hanya pemilik NFT yang berhasil.")
    accounts = c.accounts()[:10]
    with st.form("form_transfer"):
        token_id = st.number_input("Token ID", min_value=1, value=1, step=1)
        pilihan = st.selectbox("Penerima", accounts + ["Alamat lain..."],
                               format_func=lambda a: a if a == "Alamat lain..." else f"{short(a)} - {c.role_label(a)}")
        lain = st.text_input("Alamat penerima (jika memilih 'Alamat lain...')")
        go = st.form_submit_button("Transfer NFT", type="primary")
    if go:
        tujuan = lain.strip() if pilihan == "Alamat lain..." else pilihan
        if not (tujuan.startswith("0x") and len(tujuan) == 42):
            st.session_state["last_result"] = {"ok": False, "label": "Transfer NFT",
                                               "error": "Alamat penerima harus berformat 0x + 40 karakter hex."}
        else:
            try:
                common.submit(ctx, "transferFrom", [c.get_owner(int(token_id)), tujuan, int(token_id)], "Transfer NFT")
            except Exception as e:  # noqa: BLE001
                st.session_state["last_result"] = {"ok": False, "label": "Transfer NFT", "error": friendly_error(e)}
common.show_result()
