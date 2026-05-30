"""지역별 매매/전세 가격 시계열 분석 페이지."""
import plotly.graph_objects as go
import streamlit as st

from utils import data_loader as dl

st.set_page_config(page_title="가격분석", page_icon="📈", layout="wide")
st.title("📈 지역별 가격 추이")

price = dl.load_price()
jeonse = dl.load_jeonse()

# 선택 가능한 (시도, 구군) — 집계행 제외
regions = [c for c in price.columns if c[0] in dl.SIDO_ABBRS]
sido_list = sorted({c[0] for c in regions})

# ---------------------------------------------------------------------------
# 사이드바
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ 지역 선택")
    sido = st.selectbox("시도", sido_list)
    gugun_list = sorted({c[1] for c in regions if c[0] == sido})
    gugun = st.selectbox("구군", gugun_list)
    show_jeonse = st.checkbox("전세가 함께 보기", value=True)

key = (sido, gugun)
sale_series = price[key].dropna()
jeonse_series = jeonse[key].dropna() if key in jeonse.columns else None

# ---------------------------------------------------------------------------
# 요약 지표
# ---------------------------------------------------------------------------
c1, c2, c3 = st.columns(3)
c1.metric("최신 매매가", f"{int(sale_series.iloc[-1]):,} 만원")
yoy = (sale_series.iloc[-1] / sale_series.iloc[-13] - 1) * 100 if len(sale_series) > 13 else float("nan")
c2.metric("최근 1년 증감", f"{yoy:.2f} %" if yoy == yoy else "N/A")
if jeonse_series is not None and len(jeonse_series):
    ratio = jeonse_series.iloc[-1] / sale_series.iloc[-1] * 100
    c3.metric("전세가율", f"{ratio:.1f} %")

# ---------------------------------------------------------------------------
# 시계열 차트
# ---------------------------------------------------------------------------
fig = go.Figure()
fig.add_trace(go.Scatter(x=sale_series.index, y=sale_series.values,
                         name="매매가", line=dict(color="#d62728")))
if show_jeonse and jeonse_series is not None and len(jeonse_series):
    fig.add_trace(go.Scatter(x=jeonse_series.index, y=jeonse_series.values,
                             name="전세가", line=dict(color="#1f77b4")))
fig.update_layout(
    title=f"{sido} {gugun} 아파트 평균 가격 (만원)",
    xaxis_title="", yaxis_title="가격 (만원)",
    hovermode="x unified", height=460,
)
st.plotly_chart(fig, width='stretch')

# ---------------------------------------------------------------------------
# 연도별 증감률 막대
# ---------------------------------------------------------------------------
yearly = sale_series.resample("YE").last()
yearly_pct = yearly.pct_change().dropna() * 100
if len(yearly_pct):
    bar = go.Figure(go.Bar(
        x=[d.year for d in yearly_pct.index],
        y=yearly_pct.values,
        marker_color=["#2ca02c" if v >= 0 else "#d62728" for v in yearly_pct.values],
    ))
    bar.update_layout(title="연도별 매매가 증감률 (%)", height=320,
                      xaxis_title="연도", yaxis_title="증감률 (%)")
    st.plotly_chart(bar, width='stretch')
