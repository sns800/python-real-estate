"""수요 분석 페이지 — 4가지 조건 기반 수요 과잉 지역 자동 선별.

조건 (모두 충족 시 선별):
 1. 매매가 1% 이상 상승
 2. 전세가 1% 이상 상승
 3. 전세 상승률 > 매매 상승률
 4. 현재가 > 직전 3년 최고치
"""
from datetime import datetime

import plotly.graph_objects as go
import streamlit as st
from dateutil.relativedelta import relativedelta

from utils import data_loader as dl

st.set_page_config(page_title="수요분석", page_icon="🔍", layout="wide")
st.title("🔍 수요 과잉 지역 선별")

price = dl.load_price()
jeonse = dl.load_jeonse()

available = list(price.index)
labels = [d.strftime("%Y.%m") for d in available]

with st.sidebar:
    st.header("⚙️ 분석 설정")
    # 직전 3년 데이터가 필요하므로 기준일 후보는 37번째 이후로 제한
    valid_idx = [i for i in range(len(available)) if i >= 36]
    base_label = st.selectbox(
        "기준 시점",
        [labels[i] for i in valid_idx],
        index=len(valid_idx) - 1,
    )
    time_range = st.slider("비교 기간(개월)", 6, 24, 12, step=6)

index_date = available[labels.index(base_label)]

st.markdown(
    f"**기준 시점**: {base_label} · **비교 기간**: 최근 {time_range}개월 / "
    f"직전 최고치 비교 {time_range * 3}개월"
)

# ---------------------------------------------------------------------------
# 수요 조건 평가
# ---------------------------------------------------------------------------
try:
    demand_df = dl.compute_demand(price, jeonse, index_date, time_range)
except KeyError:
    st.error("선택한 기준 시점에 해당하는 데이터가 부족합니다. 다른 시점을 선택하세요.")
    st.stop()

# 집계행/권역 제외
demand_df = demand_df[[i[0] in dl.SIDO_ABBRS for i in demand_df.index]]

st.metric("4개 조건을 모두 충족한 지역", f"{len(demand_df):,} 곳")

if demand_df.empty:
    st.info("해당 조건을 모두 만족하는 지역이 없습니다.")
    st.stop()

# 표 출력
table = demand_df.copy()
table.index = [f"{si} {gu}" for si, gu in table.index]
st.dataframe(
    table[["매매증감률", "전세증감률", "최댓값대비증감률"]]
    .mul(100).round(2)
    .rename(columns=lambda c: c + "(%)"),
    width='stretch',
)

# ---------------------------------------------------------------------------
# 선택 지역 상세 그래프
# ---------------------------------------------------------------------------
st.subheader("📊 선택 지역 매매/전세 추이")
region_labels = [f"{si} {gu}" for si, gu in demand_df.index]
chosen = st.selectbox("지역 선택", region_labels)
si, gu = chosen.split(" ", 1)

prev_date = index_date - relativedelta(months=time_range)
prev_date2 = index_date - relativedelta(months=time_range * 3)
graph_start = index_date - relativedelta(months=time_range * 3)
graph_end = index_date + relativedelta(months=time_range * 3)

sale = price[(si, gu)][graph_start:graph_end].dropna()
jx = jeonse[(si, gu)][graph_start:graph_end].dropna()

fig = go.Figure()
fig.add_trace(go.Scatter(x=sale.index, y=sale.values, name="매매가",
                         line=dict(color="#d62728")))
fig.add_trace(go.Scatter(x=jx.index, y=jx.values, name="전세가",
                         line=dict(color="#1f77b4")))
for d, color in [(index_date, "crimson"), (prev_date, "seagreen"), (prev_date2, "seagreen")]:
    fig.add_vline(x=d, line_dash="dash", line_color=color, opacity=0.6)
fig.update_layout(title=f"{chosen} 매매/전세 추이 (만원)", height=460,
                  hovermode="x unified")
st.plotly_chart(fig, width='stretch')
