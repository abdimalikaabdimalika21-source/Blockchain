import streamlit as st

import common
from ijazah_client import friendly_error, hash_from_uri, sha256_hex

ctx = common.get_ctx()
ctx.need_contract()
c = ctx.client

st.title("✅ Verifikasi Ijazah")
st.caption("Terbuka untuk siapa saja dan tanpa biaya transaksi (fungsi view: `cekIjazah`, `cekIjazahByTokenId`).")

modes = ["Nomor ijazah", "Token ID", "Unggah PDF (hash)", "Input hash"]
q_nomor = st.query_params.get("nomor")
mode = st.radio("Verifikasi berdasarkan", modes, horizontal=True, index=0)

nomor_in, token_in, hash_in, pdf_cek = "", "", "", None
if mode == "Nomor ijazah":
    nomor_in = st.text_input("Nomor ijazah", value=q_nomor or "")
    pdf_cek = st.file_uploader("(Opsional) Unggah PDF untuk dicocokkan dengan hash di blockchain", type=["pdf"])
elif mode == "Token ID":
    token_in = st.text_input("Token ID")
    pdf_cek = st.file_uploader("(Opsional) Unggah PDF untuk dicocokkan dengan hash di blockchain", type=["pdf"])
elif mode == "Unggah PDF (hash)":
    f = st.file_uploader("Unggah PDF ijazah", type=["pdf"])
    hash_in = sha256_hex(f.getvalue()) if f else ""
else:
    hash_in = st.text_input("Hash SHA-256 (64 karakter hex)").strip().lower()

auto = bool(q_nomor) and mode == "Nomor ijazah"  # dibuka dari QR Code
if st.button("Verifikasi", type="primary") or auto:
    try:
        d, alasan = None, ""
        if mode == "Nomor ijazah":
            if not nomor_in.strip():
                raise ValueError("Nomor ijazah wajib diisi.")
            d = c.cek_ijazah(nomor_in.strip())
        elif mode == "Token ID":
            if not token_in.strip().isdigit():
                raise ValueError("Token ID harus berupa angka.")
            d = c.cek_by_token(int(token_in))
        else:
            if len(hash_in) != 64:
                raise ValueError("Hash tidak valid. Unggah PDF atau isi 64 karakter hex.")
            d = c.find_by_hash(hash_in)
            if d is None:
                d = {"ada": False}

        common.verification_counter()["n"] += 1

        if not d["ada"]:
            st.error("❌ TIDAK VALID: ijazah tidak ditemukan di blockchain.")
        else:
            d["hashDokumen"] = hash_from_uri(c.token_uri(d["tokenId"]))
            cocok = True
            if pdf_cek is not None:
                cocok = sha256_hex(pdf_cek.getvalue()) == d["hashDokumen"]
            if not cocok:
                st.error("❌ TIDAK VALID: hash PDF yang diunggah berbeda dengan hash yang tercatat di blockchain "
                         "(dokumen mungkin telah diubah).")
            elif d["sudahValid"]:
                st.success("✅ VALID: ijazah tercatat dan telah disetujui 3 validator.")
                if pdf_cek is not None or mode in ("Unggah PDF (hash)", "Input hash"):
                    st.success("Hash dokumen cocok dengan yang tercatat di blockchain.")
            else:
                st.warning(f"⏳ TIDAK VALID (belum sah): baru {d['jumlahPersetujuan']} dari 3 persetujuan validator.")
            st.table({"Data": ["Nomor ijazah", "Nama", "NIM", "Program studi", "Tahun lulus", "Penerbit", "Token ID"],
                      "Isi": [d["nomorIjazah"], d["nama"], d["nim"], d["prodi"], d["tahunLulus"], d["penerbit"],
                              str(d["tokenId"])]})
            st.caption("Hash dokumen tercatat")
            st.code(d["hashDokumen"] or "(tidak ada)", language=None)
    except ValueError as e:
        st.error(str(e))
    except Exception as e:  # noqa: BLE001
        st.error(friendly_error(e))
