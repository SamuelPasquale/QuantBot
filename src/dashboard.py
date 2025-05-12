import streamlit as st
import pandas as pd
import pathlib
from datetime import datetime, date

# Optionally import flatten_all for manual override
from trade_executor import flatten_all

# --- Page configuration ---
st.set_page_config(
    page_title="QuantBot Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("📊 QuantBot Live Dashboard")

# --- Load trade log ---
log_path = pathlib.Path("trade_log.csv")
if not log_path.exists():
    st.warning("No trades have been logged yet. Run the bot to generate trade_log.csv.")
    st.stop()

df = pd.read_csv(log_path)
df["ts"] = pd.to_datetime(df["ts"])
# Closed and open trades
df_closed = df[df.realized_pnl.notna() & (df.realized_pnl != "")].copy()
df_closed["pnl"] = pd.to_numeric(df_closed.realized_pnl, errors="coerce").fillna(0)

df_open = df[df.realized_pnl.isna() | (df.realized_pnl == "")].copy()

# --- Metrics ---
col1, col2, col3 = st.columns(3)
if not df_closed.empty:
    total_pnl = df_closed["pnl"].sum()
    num_trades = len(df_closed)
    win_rate = (df_closed["pnl"] > 0).mean()
else:
    total_pnl = 0.0
    num_trades = 0
    win_rate = 0.0

col1.metric("🏆 Total Realized PnL", f"${total_pnl:,.2f}")
col2.metric("📈 Closed Trades", f"{num_trades}")
col3.metric("🟢 Win Rate", f"{win_rate:.1%}")

# --- Daily PnL chart ---
st.subheader("Cumulative Realized PnL")
equity = df_closed.copy()
equity = equity.sort_values("ts")
equity["cum_pnl"] = equity["pnl"].cumsum()
st.line_chart(equity.set_index("ts")["cum_pnl"], height=300)

# --- Open positions table ---
st.subheader("🔓 Open Positions")
st.dataframe(df_open, use_container_width=True)

# --- Closed trades table ---
st.subheader("✅ Recent Closed Trades")
st.dataframe(df_closed.tail(20), use_container_width=True)

# --- Manual overrides ---
st.sidebar.header("Manual Controls")
if st.sidebar.button("Flatten All Positions"):
    try:
        flatten_all()
        st.sidebar.success("Called flatten_all(): all positions closed.")
    except Exception as e:
        st.sidebar.error(f"Error flattening positions: {e}")

# --- Refresh info ---
st.sidebar.markdown("---")
st.sidebar.write(f"Last updated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")
