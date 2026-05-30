"""데이터 로딩 및 전처리 모듈

기존 Jupyter 노트북(2.x~5.x)의 전처리 함수를 이식하고
Streamlit 캐싱(@st.cache_data)을 적용한다.

⚠️ 참고: KB 주택가격지수(.xls)는 xlwings 의존이라 서버/Linux 환경에서 열 수 없다.
   따라서 본 앱은 한국감정원 평균 매매/전세가격(xlsx)을 기본 시계열 데이터로 사용한다.
   (두 데이터 모두 'DatetimeIndex × (시도, 구군) MultiIndex 컬럼' 구조로 동일하므로
    demand() 등 기존 분석 함수를 그대로 재사용할 수 있다.)
"""
from pathlib import Path
import json

import pandas as pd
import streamlit as st

# ---------------------------------------------------------------------------
# 경로 상수
# ---------------------------------------------------------------------------
DATA_DIR = Path(__file__).resolve().parent.parent / "데이터"

PRICE_PATH = DATA_DIR / "평균매매가격_아파트.xlsx"
JEONSE_PATH = DATA_DIR / "평균전세가격_아파트.xlsx"
GRADUATE_PATH = DATA_DIR / "2018년 2차_졸업생의 진로 현황(전체).xlsx"
ACADEMY_PATH = DATA_DIR / "2018년 시도별 행정구역별 사설학원 현황.xlsx"
SCHOOL_PATH = DATA_DIR / "2018년_공시대상학교정보(전체).xlsx"
PERMISSION_PATH = DATA_DIR / "주택건설인허가실적.xlsx"
UNSOLD_PATH = DATA_DIR / "시·군·구별+미분양현황_2082_128_20181229151931.xlsx"
HOUSE_N_PATH = DATA_DIR / "행정구역_시군구_별_주민등록세대수_20190107134842.xlsx"
LOCAL_CODE_PATH = DATA_DIR / "KIKcd_B.20190101.xlsx"
GEOJSON_PATH = DATA_DIR / "json 변환결과" / "TL_SCCO_SIG_WGS84.json"

# 법정동코드 파일의 전체 시도명 → 감정원/노트북에서 쓰는 약어
SIDO_MAP = {
    "서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구",
    "인천광역시": "인천", "광주광역시": "광주", "대전광역시": "대전",
    "울산광역시": "울산", "세종특별자치시": "세종", "경기도": "경기",
    "강원도": "강원", "강원특별자치도": "강원", "충청북도": "충북",
    "충청남도": "충남", "전라북도": "전북", "전북특별자치도": "전북",
    "전라남도": "전남", "경상북도": "경북", "경상남도": "경남",
    "제주특별자치도": "제주", "제주도": "제주",
}

# 시·도 약어 집합 (집계/권역 행 제외용)
SIDO_ABBRS = set(SIDO_MAP.values())


def get_sido(x: str) -> str:
    """주소 문자열의 첫 토큰을 시도 약어로 변환 (노트북 4.x get_sido 이식)."""
    temp = x.split(" ")[0]
    if len(temp) != 4:
        return temp[:2]
    return temp[0] + temp[2]


# ---------------------------------------------------------------------------
# 감정원 평균 가격 (매매 / 전세)
# ---------------------------------------------------------------------------
def _gamjungwon_price_preprocessing(path) -> pd.DataFrame:
    """감정원 평균 아파트 가격 엑셀 → (시도, 구군) MultiIndex 컬럼 + 날짜 인덱스.

    노트북 4.1 [예제 4.10] gamjungwon_price_preprocessing 이식.
    """
    row_price = pd.read_excel(path, skiprows=10)

    big_col = []
    for num, temp in enumerate(row_price["지 역"]):
        if pd.isna(temp):
            big_col.append(big_col[num - 1])
        else:
            big_col.append(temp)

    small_col = []
    addr_cols = ["지 역", "Unnamed: 1", "Unnamed: 2", "Unnamed: 3"]
    for num in range(len(row_price)):
        temp_list = list(row_price[addr_cols].iloc[num])
        for temp in temp_list[3::-1]:
            if not pd.isna(temp):
                small_col.append(temp)
                break

    row_price.index = [big_col, small_col]
    transposed = row_price.drop(addr_cols, axis=1).T

    time_index = []
    for time in transposed.index:
        temp = time.split(" ")
        time_index.append(temp[0][:-1] + "." + temp[1][:-1])
    transposed.index = pd.to_datetime(time_index, format="%Y.%m")
    # 일부 셀에 '-' 등 문자열이 섞여 있으므로 숫자형으로 강제 변환
    return transposed.apply(pd.to_numeric, errors="coerce")


@st.cache_data(show_spinner="평균 매매가격 데이터를 불러오는 중…")
def load_price() -> pd.DataFrame:
    return _gamjungwon_price_preprocessing(PRICE_PATH)


@st.cache_data(show_spinner="평균 전세가격 데이터를 불러오는 중…")
def load_jeonse() -> pd.DataFrame:
    return _gamjungwon_price_preprocessing(JEONSE_PATH)


# ---------------------------------------------------------------------------
# 법정동코드 ↔ 지역명 매핑 (지도 Choropleth용)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_sigungu_lookup() -> dict:
    """(시도약어, 구군명) → 법정동코드 앞 5자리(SIG_CD) 딕셔너리."""
    lc = pd.read_excel(LOCAL_CODE_PATH)
    sig = lc[lc["시군구명"].notna() & lc["읍면동명"].isna()].copy()
    sig["sig_cd"] = sig["법정동코드"].astype(str).str[:5]
    sig["시도"] = sig["시도명"].map(SIDO_MAP)

    lookup: dict = {}
    for _, r in sig.iterrows():
        if pd.isna(r["시도"]):
            continue
        full = str(r["시군구명"])
        lookup[(r["시도"], full)] = r["sig_cd"]
        # '성남시 분당구' 처럼 자치구가 있는 경우 마지막 토큰(구)도 후보 등록
        last = full.split(" ")[-1]
        lookup.setdefault((r["시도"], last), r["sig_cd"])
    return lookup


@st.cache_data(show_spinner=False)
def load_geojson() -> dict:
    with open(GEOJSON_PATH, encoding="utf-8") as f:
        return json.load(f)


def region_change_df(price_df: pd.DataFrame, start_ts, end_ts) -> pd.DataFrame:
    """두 시점 사이의 시군구별 가격 증감률 + 법정동코드 테이블 생성.

    반환 컬럼: sig_cd, 시도, 구군, 시작가, 종료가, 증감률(%)
    """
    lookup = load_sigungu_lookup()
    start = price_df.loc[start_ts]
    end = price_df.loc[end_ts]
    change = (end - start) / start * 100

    rows = []
    for (si, gu), pct in change.items():
        if si not in SIDO_ABBRS:  # 전국/수도권/권역 등 집계행 제외
            continue
        code = lookup.get((si, gu))
        if code is None or pd.isna(pct):
            continue
        rows.append({
            "sig_cd": code,
            "시도": si,
            "구군": gu,
            "시작가": int(start[(si, gu)]),
            "종료가": int(end[(si, gu)]),
            "증감률": round(float(pct), 2),
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 수요 분석 (노트북 3.1 demand 이식)
# ---------------------------------------------------------------------------
def compute_demand(price_index, jeonse_index, index_date, time_range: int) -> pd.DataFrame:
    """매매/전세 지수로 4가지 수요 조건을 평가해 충족 지역만 반환."""
    from dateutil.relativedelta import relativedelta

    prev_date = index_date - relativedelta(months=time_range)
    prev_date2 = index_date - relativedelta(months=time_range * 3)

    df = pd.DataFrame()
    df["매매증감률"] = (price_index.loc[index_date] - price_index.loc[prev_date]) / price_index.loc[prev_date].replace(0, None)
    df["전세증감률"] = (jeonse_index.loc[index_date] - jeonse_index.loc[prev_date]) / jeonse_index.loc[prev_date].replace(0, None)
    df["이전최대값"] = price_index[prev_date2:index_date][:-1].max()
    df["최댓값대비증감률"] = (price_index.loc[index_date] - df["이전최대값"]) / df["이전최대값"].replace(0, None)

    df["매매가상승"] = df["매매증감률"] > 0.01
    df["전세가상승"] = df["전세증감률"] > 0.01
    df["더빠른전세상승"] = df["전세증감률"] > df["매매증감률"]
    df["최댓값대비상승"] = df["최댓값대비증감률"] > 0
    df["수요총합"] = df[["매매가상승", "전세가상승", "더빠른전세상승", "최댓값대비상승"]].sum(axis=1)

    df = df[df["수요총합"] == 4]

    # 시-도 == 구-군 인 집계행 제거 (시군 단위만 남김)
    selected = [name for name in df.index if name[0] != name[1]]
    return df.loc[selected]


# ---------------------------------------------------------------------------
# 공급: 인허가 / 미분양
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_permission() -> pd.DataFrame:
    """주택건설인허가실적 (노트북 3.2 [예제 3.26] 이식)."""
    raw = pd.read_excel(PERMISSION_PATH, skiprows=10, index_col=0)
    t = raw.T
    new_index = []
    for old in t.index:
        parts = old.split(" ")
        new_index.append(parts[0][:4] + "." + parts[1][:2])
    t.index = pd.to_datetime(new_index, format="%Y.%m")
    t.columns.name = None
    return t


@st.cache_data(show_spinner=False)
def load_unsold() -> pd.DataFrame:
    """시군구별 미분양현황 (노트북 3.2 [예제 3.29] 이식)."""
    raw = pd.read_excel(UNSOLD_PATH, skiprows=1, index_col=0)
    if "시군구" in raw.columns:
        del raw["시군구"]
    t = raw.T
    t.index = pd.to_datetime(t.index)
    t.columns.name = None
    return t


# ---------------------------------------------------------------------------
# 학군: 특목고 진학 / 학원 / 학교 위경도
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="졸업생 진로 데이터를 불러오는 중…")
def load_graduate() -> pd.DataFrame:
    """특목고 진학 데이터 (노트북 4.1 [예제 4.5] 이식)."""
    raw = pd.read_excel(GRADUATE_PATH, sheet_name="2018_졸업생의 진로 현황(중)")
    sel = raw[["지역", "학교명", "정보공시 \n 학교코드", "졸업자.2",
               "(특수목적고)과학고 진학자.2", "(특수목적고)외고ㆍ국제고 진학자.2"]]
    sel.columns = ["지역", "학교명", "학교코드", "졸업자", "과고", "외고"]
    data = sel.drop(0).copy()
    data["과고"] = pd.to_numeric(data["과고"])
    data["외고"] = pd.to_numeric(data["외고"])
    data["졸업자"] = pd.to_numeric(data["졸업자"])
    data["총합"] = data["과고"] + data["외고"]
    data["시도"] = data["지역"].dropna().apply(get_sido)
    data["구군"] = data["지역"].dropna().apply(lambda x: x.split(" ")[1])
    # 누락 지역 예외 처리
    for idx, si, gu in [(588, "부산", "기장군"), (3011, "경북", "예천군")]:
        if idx in data.index:
            data.at[idx, "시도"] = si
            data.at[idx, "구군"] = gu
    return data


@st.cache_data(show_spinner=False)
def load_academy() -> pd.DataFrame:
    """사설학원 현황 - 입시검정및보습 (노트북 4.1 [예제 4.22] 이식)."""
    raw = pd.read_excel(ACADEMY_PATH, skiprows=3)
    data = raw[raw["분야"] == "입시검정및보습"]
    data = data[["시도", "행정구역", "학원수", "정원\n(수강자수)", "강사수",
                 "강의실수", "월평균교습시간", "월평균교습비(원)"]]
    data.columns = ["시도", "구군", "학원수", "수강자수", "강사수",
                    "강의실수", "월평균교습시간", "월평균교습비"]
    return data


@st.cache_data(show_spinner=False)
def load_school() -> pd.DataFrame:
    """학교 위경도 정보 (노트북 5 [예제 5.4] 이식)."""
    raw = pd.read_excel(SCHOOL_PATH)
    data = raw[["정보공시 \n 학교코드", "학교명", "위도", "경도"]]
    data.columns = ["학교코드", "학교명", "위도", "경도"]
    return data.drop_duplicates()


# ---------------------------------------------------------------------------
# 일자리: 세대수 (고용통계 파일은 저장소에 없을 수 있음 → 페이지에서 안내)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_house_number() -> pd.DataFrame:
    """주민등록 세대수 (노트북 4.2 [예제 4.34] 이식)."""
    raw = pd.read_excel(HOUSE_N_PATH)
    raw.columns = ["시도", "구군", "세대수"]
    big_col = []
    for num, temp in enumerate(raw["시도"]):
        big_col.append(big_col[num - 1] if pd.isna(temp) else temp)
    raw["시도"] = big_col

    def _abbr(x):
        return x[:2] if len(x) != 4 else x[0] + x[2]

    raw["시도"] = raw["시도"].apply(_abbr)
    return raw[raw["구군"] != "소계"]
