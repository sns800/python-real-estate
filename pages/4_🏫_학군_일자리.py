"""학군·일자리 분석 — 비가격 요인과 집값 상관관계.

탭 구성:
 1. 특목고 진학률 vs 평균 매매가격
 2. 학원 수 vs 평균 매매가격
 3. 세대수 vs 평균 매매가격 (고용 데이터 있으면 고용비율 추가)
 4. 서울 학군 지도 (특목고 진학률 상·하위 학교)
"""
import folium
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium

from utils import data_loader as dl

st.set_page_config(page_title="학군·일자리", page_icon="🏫", layout="wide")
st.title("🏫 학군·일자리 분석")

price = dl.load_price()
ANALYSIS_DATE = price.index.max()  # 최신 가용 시점
st.caption(f"가격 기준 시점: {ANALYSIS_DATE:%Y.%m}")


def sido_price(sido: str):
    """시도 대표 평균 매매가격 (집계 컬럼 (시도,시도))."""
    try:
        return float(price.loc[ANALYSIS_DATE][(sido, sido)])
    except (KeyError, TypeError):
        return np.nan


def scatter_with_trend(x, y, names, x_title, y_title, title):
    """plotly 산점도 + numpy 1차 회귀선."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=y, mode="markers+text", text=names,
                             textposition="top center",
                             marker=dict(size=11, color="#1f77b4", opacity=0.7)))
    mask = ~(np.isnan(x) | np.isnan(y))
    if mask.sum() >= 2:
        coef = np.polyfit(np.asarray(x)[mask], np.asarray(y)[mask], 1)
        xs = np.linspace(np.nanmin(x), np.nanmax(x), 50)
        fig.add_trace(go.Scatter(x=xs, y=np.polyval(coef, xs), mode="lines",
                                 name="추세선", line=dict(color="orange", dash="dash")))
    fig.update_layout(title=title, xaxis_title=x_title, yaxis_title=y_title,
                      height=520, showlegend=False)
    return fig


tab1, tab2, tab3, tab4 = st.tabs(
    ["특목고 진학률", "학원 수", "세대수", "서울 학군 지도"]
)

# ---------------------------------------------------------------------------
# 탭 1: 특목고 진학률 vs 가격
# ---------------------------------------------------------------------------
with tab1:
    gradu = dl.load_graduate()
    gradu_sido = gradu.groupby("시도")[["졸업자", "과고", "외고", "총합"]].sum()
    gradu_sido["진학률"] = gradu_sido["총합"] / gradu_sido["졸업자"] * 100
    gradu_sido["평균매매가격"] = [sido_price(s) for s in gradu_sido.index]
    g = gradu_sido.dropna(subset=["평균매매가격"])

    st.plotly_chart(
        scatter_with_trend(g["진학률"].values, g["평균매매가격"].values,
                           list(g.index), "특목고 진학률 (%)", "평균 매매가격 (만원)",
                           "시도별 특목고 진학률 vs 평균 아파트 매매가격"),
        width='stretch',
    )
    st.dataframe(g[["졸업자", "총합", "진학률", "평균매매가격"]].round(2),
                 width='stretch')

# ---------------------------------------------------------------------------
# 탭 2: 학원 수 vs 가격
# ---------------------------------------------------------------------------
with tab2:
    aca = dl.load_academy()
    aca_sido = aca.groupby("시도")[["학원수", "수강자수", "강사수"]].sum()
    aca_sido["평균매매가격"] = [sido_price(s) for s in aca_sido.index]
    a = aca_sido.dropna(subset=["평균매매가격"])

    st.plotly_chart(
        scatter_with_trend(a["학원수"].values, a["평균매매가격"].values,
                           list(a.index), "입시·보습 학원 수", "평균 매매가격 (만원)",
                           "시도별 학원 수 vs 평균 아파트 매매가격"),
        width='stretch',
    )
    st.dataframe(a.round(2), width='stretch')

# ---------------------------------------------------------------------------
# 탭 3: 세대수 vs 가격
# ---------------------------------------------------------------------------
with tab3:
    house = dl.load_house_number()
    house_sido = house.groupby("시도")[["세대수"]].sum()
    house_sido["평균매매가격"] = [sido_price(s) for s in house_sido.index]
    h = house_sido.dropna(subset=["평균매매가격"])

    st.plotly_chart(
        scatter_with_trend(h["세대수"].values, h["평균매매가격"].values,
                           list(h.index), "세대수", "평균 매매가격 (만원)",
                           "시도별 세대수 vs 평균 아파트 매매가격"),
        width='stretch',
    )
    st.info(
        "ℹ️ 고용 데이터(`지역고용통계.xls`)가 저장소에 포함되면 "
        "세대수 대비 고용비율 분석을 추가할 수 있습니다. "
        "(통계청 KOSIS / 고용노동부 공공데이터에서 확보 가능)"
    )

# ---------------------------------------------------------------------------
# 탭 4: 서울 학군 지도
# ---------------------------------------------------------------------------
with tab4:
    gradu = dl.load_graduate()
    school = dl.load_school()
    merged = gradu.merge(school, on="학교코드", how="inner", suffixes=("", "_s"))
    seoul = merged[merged["시도"] == "서울"].copy()
    seoul["비율"] = seoul["총합"] / seoul["졸업자"] * 100
    threshold = st.slider("특목고 진학률 기준 (%)", 1, 10, 3)

    seoul_map = folium.Map(location=[37.5614, 126.9752], zoom_start=11,
                           tiles="cartodbpositron")
    high = seoul[seoul["비율"] >= threshold]
    low = seoul[seoul["비율"] < threshold]
    for _, r in high.iterrows():
        if r["위도"] and r["경도"]:
            folium.CircleMarker([r["위도"], r["경도"]], radius=6,
                                color="crimson", fill=True, fill_color="crimson",
                                popup=f"{r['학교명']} ({r['비율']:.1f}%)").add_to(seoul_map)
    for _, r in low.iterrows():
        if r["위도"] and r["경도"]:
            folium.CircleMarker([r["위도"], r["경도"]], radius=4,
                                color="#3186cc", fill=True, fill_color="#3186cc",
                                opacity=0.5).add_to(seoul_map)

    st.caption(f"🔴 진학률 {threshold}% 이상  ·  🔵 그 미만  (서울 중학교)")
    st_folium(seoul_map, width=None, height=560, returned_objects=[])
