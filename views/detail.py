import pandas as pd
import streamlit as st

import common

ctx = common.get_ctx()
ctx.need_contract()
c = ctx.client

st.title("🔎 Detail Ijazah")
rows = c.list_all()
if not rows:
    st.info("Belum ada ijazah di blockchain.")
    st.stop()

nomors = [r["nomorIjazah"] for r in rows]
want = st.query_params.get("nomor") or st.session_state.get("detail_nomor")
idx = nomors.index(want) if want in nomors else 0
nomor = st.selectbox("Pilih ijazah (nomor)", nomors, index=idx)
d = next(r for r in rows if r["nomorIjazah"] == nomor)
tid = d["tokenId"]

if d["sudahValid"]:
    st.success("IJAZAH SAH ✅ (disetujui 3 validator)")
else:
    st.warning(f"BELUM SAH ⏳ ({d['jumlahPersetujuan']} dari 3 persetujuan)")

left, right = st.columns([2, 1])
with left:
    info = {"Token ID": tid, "Nomor ijazah": d["nomorIjazah"], "NIM": d["nim"], "Nama": d["nama"],
            "Program studi": d["prodi"], "Universitas": d["universitas"], "Tahun lulus": d["tahunLulus"],
            "Penerbit": d["penerbit"]}
    st.table(pd.DataFrame({"Data": info.keys(), "Isi": [str(v) for v in info.values()]}).set_index("Data"))
    st.markdown("**Alamat wallet penerbit**")
    st.code(c.penerbit_address(tid), language=None)
    st.markdown("**Pemilik NFT saat ini**")
    st.code(c.get_owner(tid), language=None)
    st.markdown("**Hash dokumen / metadata NFT**")
    st.code(d["tokenURI"], language=None)
    st.markdown("**Persetujuan validator**")
    for addr, nama_v in c.validator_labels().items():
        st.write(f"- {nama_v}: " + ("✅ sudah" if c.has_approved(nomor, addr) else "⬜ belum"))
with right:
    url = common.verify_url(ctx, nomor)
    png = common.qr_png(url)
    st.markdown("**QR Code verifikasi**")
    if png:
        st.image(png, width=220)
    else:
        st.info("Pasang library QR: `pip install qrcode[pil]`")
    st.caption("Memindai kode ini membuka halaman Verifikasi untuk ijazah tersebut.")
    st.code(url, language=None)
