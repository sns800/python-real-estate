"""국토교통부 아파트 매매 실거래가 공공 API 클라이언트.

엔드포인트 : http://apis.data.go.kr/1613000/RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev
파라미터   : LAWD_CD(법정동코드 앞 5자리), DEAL_YMD(YYYYMM), serviceKey
응답       : XML

서비스키는 환경변수 MOLIT_API_KEY 로 주입한다.
data.go.kr 의 "일반 인증키(Decoding)" 값을 사용하면 requests 가 알아서 인코딩한다.
"""
from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from datetime import datetime

import pandas as pd
import requests
from dateutil.relativedelta import relativedelta
from dotenv import load_dotenv

load_dotenv()

BASE_URL = (
    "http://apis.data.go.kr/1613000/RTMSDataSvcAptTradeDev/"
    "getRTMSDataSvcAptTradeDev"
)

# 응답 XML 태그 → 사람이 읽기 쉬운 컬럼명
FIELD_MAP = {
    "aptNm": "아파트",
    "dealAmount": "거래금액",
    "excluUseAr": "전용면적",
    "floor": "층",
    "buildYear": "건축년도",
    "dealYear": "년",
    "dealMonth": "월",
    "dealDay": "일",
    "umdNm": "법정동",
    "jibun": "지번",
    "roadNm": "도로명",
    "cdealType": "해제여부",
    "estateAgentSggNm": "중개사소재지",
}


class MolitApiError(RuntimeError):
    """공공 API가 정상 결과(코드 00)를 반환하지 않은 경우."""


def _get_service_key() -> str:
    key = os.getenv("MOLIT_API_KEY")
    if not key:
        raise MolitApiError(
            "MOLIT_API_KEY 환경변수가 설정되지 않았습니다. "
            ".env 파일에 발급받은 인증키를 입력하세요."
        )
    return key


def fetch_apt_trade(lawd_cd: str, deal_ymd: str, num_rows: int = 1000) -> pd.DataFrame:
    """특정 지역·계약월의 아파트 매매 실거래 데이터를 DataFrame으로 반환.

    Parameters
    ----------
    lawd_cd : 법정동코드 앞 5자리 (예: "11680" 강남구)
    deal_ymd : 계약년월 YYYYMM (예: "202501")
    """
    params = {
        "serviceKey": _get_service_key(),
        "LAWD_CD": lawd_cd,
        "DEAL_YMD": deal_ymd,
        "numOfRows": num_rows,
        "pageNo": 1,
    }
    resp = requests.get(BASE_URL, params=params, timeout=15)
    resp.raise_for_status()

    root = ET.fromstring(resp.content)

    # 결과 코드 검증
    result_code = root.findtext(".//resultCode")
    if result_code not in (None, "00", "000"):
        msg = root.findtext(".//resultMsg") or "알 수 없는 오류"
        raise MolitApiError(f"API 오류 [{result_code}]: {msg}")

    rows = []
    for item in root.iter("item"):
        record = {child.tag: (child.text or "").strip() for child in item}
        rows.append(record)

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows).rename(columns=FIELD_MAP)

    # 타입 정리
    if "거래금액" in df.columns:
        df["거래금액"] = (
            df["거래금액"].str.replace(",", "", regex=False).astype("Int64")
        )  # 만원 단위
    for col in ["전용면적"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ["층", "건축년도", "년", "월", "일"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")

    # 계약일자 컬럼 합성
    if {"년", "월", "일"}.issubset(df.columns):
        df["계약일"] = pd.to_datetime(
            dict(year=df["년"], month=df["월"], day=df["일"]), errors="coerce"
        )

    return df


def fetch_recent_trades(lawd_cd: str, months: int = 3) -> pd.DataFrame:
    """최근 N개월치 거래를 누적해 반환."""
    base = datetime.today().replace(day=1)
    frames = []
    for i in range(months):
        ym = (base - relativedelta(months=i)).strftime("%Y%m")
        try:
            frames.append(fetch_apt_trade(lawd_cd, ym))
        except MolitApiError:
            continue
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)
