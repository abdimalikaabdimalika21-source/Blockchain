import pandas as pd
import streamlit as st

import common

ctx = common.get_ctx()
c = ctx.client

st.title("🎓 Verifikasi Ijazah Blockchain")
st.caption("Penerbitan dan verifikasi ijazah digital · ERC-721 · Proof of Authority 3 validator")

st.subheader("Status koneksi blockchain")
if not ctx.connected:
    st.error(ctx.msg)
    st.stop()
a, b, d = st.columns(3)
a.metric("Jaringan", "Terhubung ✅")
b.metric("Chain ID", c.chain_id())
d.metric("Block terbaru", c.block_number())
if ctx.contract_ok:
    st.success(f"Kontrak VerifikasiIjazah aktif di {c.address}")
else:
    st.warning(ctx.msg)
    st.stop()

rows = c.list_all()
sah = sum(r["sudahValid"] for r in rows)
st.subheader("Ringkasan")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Ijazah diterbitkan", len(rows))
m2.metric("Sudah SAH", sah)
m3.metric("Menunggu persetujuan", len(rows) - sah)
m4.metric("Total verifikasi", common.verification_counter()["n"], help="Dihitung aplikasi sejak server dijalankan.")

left, right = st.columns([1, 2])
with left:
    st.markdown("**Status sertifikat**")
    st.bar_chart(pd.DataFrame({"Jumlah": [sah, len(rows) - sah]}, index=["SAH", "Menunggu"]))
with right:
    st.markdown("**Ijazah terbaru**")
    if rows:
        st.dataframe(pd.DataFrame([{"Token ID": r["tokenId"], "Nomor": r["nomorIjazah"], "Nama": r["nama"],
                                    "Prodi": r["prodi"], "Status": common.status_label(r)}
                                   for r in reversed(rows[-5:])]), hide_index=True, width="stretch")
    else:
        st.info("Belum ada ijazah. Terbitkan lewat menu Terbitkan Ijazah.")

st.subheader("Validator")
for addr, nama in c.validator_labels().items():
    st.write(f"- **{nama}**: `{addr}`")
