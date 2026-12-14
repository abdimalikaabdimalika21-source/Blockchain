import streamlit as st

import common
from ijazah_client import sha256_hex

ctx = common.get_ctx()
ctx.need_contract()
c = ctx.client

st.title("📝 Terbitkan Ijazah")
st.caption("Hanya validator yang dapat menerbitkan. Fungsi kontrak: `inputDataIjazah` (menyimpan data dan mencetak NFT).")

if ctx.sender:
    if c.is_validator(ctx.sender):
        st.success(f"Penanda tangan {ctx.sender[:8] + '...'} adalah validator.")
    else:
        st.warning("Penanda tangan saat ini bukan validator, transaksi akan ditolak kontrak.")

st.markdown("**1. Dokumen ijazah (PDF)**")
pdf = st.file_uploader("Unggah PDF untuk menghitung hash SHA-256", type=["pdf"])
auto_hash = sha256_hex(pdf.getvalue()) if pdf else ""
doc_hash = st.text_input("Hash dokumen (SHA-256)", value=auto_hash, key=f"hash_{auto_hash}",
                         help="Terisi otomatis dari PDF. Boleh diisi manual (64 karakter hex).")

st.markdown("**2. Data lulusan**")
with st.form("form_terbit"):
    nomor = st.text_input("Nomor ijazah", placeholder="IJZ/2026/001")
    col_a, col_b = st.columns(2)
    nim = col_a.text_input("NIM", placeholder="20210001")
    nama = col_b.text_input("Nama lulusan")
    prodi = col_a.text_input("Program studi", placeholder="Teknik Informatika")
    tahun = col_b.text_input("Tahun lulus", placeholder="2026")
    univ = st.text_input("Universitas", value="UIN Siber Syekh Nurjati Cirebon")
    penerbit = st.text_input("Penerbit", value="UIN Siber Syekh Nurjati Cirebon")
    kirim = st.form_submit_button("Simpan ijazah dan cetak NFT", type="primary")

if kirim:
    errs = common.validate_ijazah(nomor, nim, nama, prodi, univ, tahun, penerbit, doc_hash)
    if not errs:
        if c.cek_ijazah(nomor.strip())["ada"]:
            errs.append("Nomor ijazah sudah terdaftar di blockchain.")
        elif c.find_by_hash(doc_hash):
            errs.append("Hash dokumen ini sudah dipakai ijazah lain.")
    if errs:
        for e in errs:
            st.error(e)
    else:
        common.submit(ctx, "inputDataIjazah",
                      [nomor.strip(), nim.strip(), nama.strip(), prodi.strip(), univ.strip(),
                       tahun.strip(), penerbit.strip(), "sha256:" + doc_hash.strip().lower()],
                      "Terbitkan ijazah")
common.show_result()
