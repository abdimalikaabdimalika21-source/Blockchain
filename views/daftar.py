import pandas as pd
import streamlit as st

import common

ctx = common.get_ctx()
ctx.need_contract()

st.title("📋 Daftar Ijazah")
st.caption("Data dibaca langsung dari smart contract.")

rows = ctx.client.list_all()
if not rows:
    st.info("Belum ada ijazah di blockchain.")
    st.stop()

cari = st.text_input("Cari (nomor, nama, atau prodi)", placeholder="mis. Teknik Informatika")
status = st.segmented_control("Status", ["Semua", "SAH", "Menunggu"], default="Semua")
view = [r for r in rows
        if (not cari or cari.lower() in f"{r['nomorIjazah']} {r['nama']} {r['prodi']}".lower())
        and (status in (None, "Semua") or (status == "SAH") == r["sudahValid"])]

df = pd.DataFrame([{"Token ID": r["tokenId"], "Nomor ijazah": r["nomorIjazah"], "Nama": r["nama"],
                    "Program studi": r["prodi"], "Tahun": r["tahunLulus"], "Status": common.status_label(r)}
                   for r in view])
st.caption(f"{len(view)} dari {len(rows)} ijazah")
sel = st.dataframe(df, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row")

picked = sel.selection.rows
if picked:
    nomor = view[picked[0]]["nomorIjazah"]
    if st.button(f"Lihat detail {nomor}", type="primary"):
        st.session_state["detail_nomor"] = nomor
        st.switch_page("views/detail.py")
else:
    st.caption("Pilih satu baris untuk membuka detailnya.")
