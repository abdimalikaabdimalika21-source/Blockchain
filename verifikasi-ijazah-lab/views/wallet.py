import pandas as pd
import streamlit as st

import common

ctx = common.get_ctx()
ctx.need_contract()
c = ctx.client

st.title("👛 Wallet & Transaksi")

addr = ctx.sender
if not addr:
    st.info("Belum ada wallet. Klik Connect Wallet di sidebar (mode MetaMask) atau pilih akun Hardhat (mode demo).")
else:
    st.markdown("**Alamat wallet aktif** (klik ikon di kanan untuk menyalin)")
    st.code(addr, language=None)
    a, b, d = st.columns(3)
    a.metric("Saldo (ETH)", f"{c.balance_eth(addr):,.4f}")
    b.metric("Peran di kontrak", c.role_label(addr))
    d.metric("NFT dimiliki", c.balance_of(addr))
    if ctx.use_metamask and ctx.mm_chain != c.chain_id():
        st.warning(f"Chain ID MetaMask ({ctx.mm_chain}) berbeda dengan RPC ({c.chain_id()}). "
                   "Pilih jaringan Hardhat Local (31337).")

st.subheader("Status transaksi terakhir")
common.show_result()
if not st.session_state.get("last_result"):
    st.caption("Belum ada transaksi pada sesi ini.")

st.subheader("Riwayat transaksi sesi ini")
log = st.session_state.get("tx_log", [])
if log:
    st.dataframe(pd.DataFrame(log), hide_index=True, width="stretch")
else:
    st.caption("Kosong.")
