"""부동산 데이터 분석 대시보드 — 홈

아실(asil.kr) 유사 부동산 분석 웹앱 프로토타입.
좌측 사이드바의 페이지 메뉴에서 지도/가격/수요/학군 분석으로 이동한다.

실행:  streamlit run app.py
"""
import streamlit as st

from utils import data_loader as dl

st.set_page_config(
    page_title="부동산 데이터 분석 대시보드",
    page_icon="🏠",
    layout="wide",
)

st.title("🏠 부동산 데이터 분석 대시보드")
st.caption("아실(asil.kr) 스타일의 지역별 부동산 분석 프로토타입")

st.markdown(
    """
    이 대시보드는 공공 데이터를 기반으로 **지역별 부동산 가격·수요·학군**을
    시각화합니다. 왼쪽 사이드바에서 분석 페이지를 선택하세요.

    | 페이지 | 내용 |
    |--------|------|
    | 🗺️ 지도분석 | 전국 시군구 가격 증감률 Choropleth 지도 |
    | 📈 가격분석 | 지역 선택 → 매매/전세 시계열 차트 |
    | 🔍 수요분석 | 4가지 조건 기반 수요 과잉 지역 자동 선별 |
    | 🏫 학군·일자리 | 특목고 진학률·학원·세대수와 집값 상관관계 |
    """
)

# ---------------------------------------------------------------------------
# 데이터 요약 카드
# ---------------------------------------------------------------------------
st.subheader("데이터 개요")
try:
    price = dl.load_price()
    sigungu_cols = [c for c in price.columns if c[0] in dl.SIDO_ABBRS and c[0] != c[1]]

    c1, c2, c3 = st.columns(3)
    c1.metric("수록 지역 수", f"{len(sigungu_cols):,} 곳")
    c2.metric("데이터 기간",
              f"{price.index.min():%Y.%m} ~ {price.index.max():%Y.%m}")
    c3.metric("최신 전국 평균 매매가",
              f"{int(price['전국']['전국'].dropna().iloc[-1]):,} 만원")
except Exception as e:  # noqa: BLE001
    st.warning(f"데이터 미리보기를 불러오지 못했습니다: {e}")

st.divider()
st.info(
    "💡 **실시간 실거래가**: `🗺️ 지도분석` 등에서 국토교통부 공공 API를 사용하려면 "
    "`.env` 파일에 `MOLIT_API_KEY` 를 설정하세요. (`.env.example` 참고)"
)
