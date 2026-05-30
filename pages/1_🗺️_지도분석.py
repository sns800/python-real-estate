"""전국 시군구 가격 증감률 Choropleth 지도 (우선 구현 기능).

감정원 평균 매매/전세가격을 두 시점 사이 증감률로 계산하고
법정동코드(SIG_CD) 기준으로 GeoJSON 위에 색으로 표현한다.
"""
import folium
import streamlit as st
from streamlit_folium import st_folium

from utils import data_loader as dl

st.set_page_config(page_title="지도분석", page_icon="🗺️", layout="wide")
st.title("🗺️ 전국 가격 증감률 지도")

# ---------------------------------------------------------------------------
# 데이터 로드
# ---------------------------------------------------------------------------
price = dl.load_price()
jeonse = dl.load_jeonse()

available = list(price.index)
labels = [d.strftime("%Y.%m") for d in available]

# ---------------------------------------------------------------------------
# 사이드바 컨트롤
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ 분석 설정")
    metric = st.radio("표시 지표", ["매매가 증감률", "전세가 증감률"])
    start_label = st.selectbox("시작 시점", labels, index=0)
    end_label = st.selectbox("종료 시점", labels, index=len(labels) - 1)

start_ts = available[labels.index(start_label)]
end_ts = available[labels.index(end_label)]

if start_ts >= end_ts:
    st.warning("종료 시점은 시작 시점보다 뒤여야 합니다.")
    st.stop()

source = price if metric.startswith("매매") else jeonse
change_df = dl.region_change_df(source, start_ts, end_ts)

if change_df.empty:
    st.error("해당 기간에 매핑 가능한 지역 데이터가 없습니다.")
    st.stop()

# ---------------------------------------------------------------------------
# 요약 지표
# ---------------------------------------------------------------------------
c1, c2, c3 = st.columns(3)
c1.metric("분석 지역 수", f"{len(change_df):,} 곳")
c2.metric("평균 증감률", f"{change_df['증감률'].mean():.2f} %")
c3.metric("상승 지역 비율",
          f"{(change_df['증감률'] > 0).mean() * 100:.0f} %")

# ---------------------------------------------------------------------------
# Choropleth 지도
# ---------------------------------------------------------------------------
geojson = dl.load_geojson()
korea_map = folium.Map(location=[36.2, 127.9], zoom_start=7, tiles="cartodbpositron")

folium.Choropleth(
    geo_data=geojson,
    data=change_df,
    columns=["sig_cd", "증감률"],
    key_on="feature.properties.SIG_CD",
    fill_color="RdYlGn",
    nan_fill_color="lightgray",
    fill_opacity=0.7,
    line_opacity=0.3,
    legend_name=f"{metric} (%)  {start_label} → {end_label}",
).add_to(korea_map)

st.caption(f"**{metric}** · {start_label} → {end_label} · 초록=상승, 빨강=하락")
st_folium(korea_map, width=None, height=560, returned_objects=[])

# ---------------------------------------------------------------------------
# 상위 / 하위 지역 테이블
# ---------------------------------------------------------------------------
ranked = change_df.assign(지역=lambda d: d["시도"] + " " + d["구군"])
col_left, col_right = st.columns(2)
with col_left:
    st.subheader("📈 상승률 상위 10")
    st.dataframe(
        ranked.sort_values("증감률", ascending=False)
        .head(10)[["지역", "증감률", "종료가"]]
        .reset_index(drop=True),
        width='stretch',
    )
with col_right:
    st.subheader("📉 하락률 상위 10")
    st.dataframe(
        ranked.sort_values("증감률")
        .head(10)[["지역", "증감률", "종료가"]]
        .reset_index(drop=True),
        width='stretch',
    )
