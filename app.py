"""Verifikasi Ijazah Blockchain - antarmuka multi-halaman (Streamlit + Web3.py).

Jalankan: streamlit run app.py
"""
import streamlit as st

st.set_page_config(page_title="Verifikasi Ijazah Blockchain", page_icon="🎓", layout="wide")

import common  # noqa: E402  (harus setelah set_page_config)

common.bootstrap()

pages = [
    st.Page("views/dashboard.py", title="Dashboard", icon="🏠", default=True, url_path="dashboard"),
    st.Page("views/daftar.py", title="Daftar Ijazah", icon="📋", url_path="daftar"),
    st.Page("views/terbitkan.py", title="Terbitkan Ijazah", icon="📝", url_path="terbitkan"),
    st.Page("views/detail.py", title="Detail Ijazah", icon="🔎", url_path="detail"),
    st.Page("views/verifikasi.py", title="Verifikasi Ijazah", icon="✅", url_path="verifikasi"),
    st.Page("views/kelola.py", title="Persetujuan & Transfer", icon="🛡️", url_path="kelola"),
    st.Page("views/wallet.py", title="Wallet & Transaksi", icon="👛", url_path="wallet"),
]
st.navigation(pages).run()
