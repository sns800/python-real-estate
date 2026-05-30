# 부동산 데이터 분석 대시보드

기존 Jupyter 노트북 기반 부동산 분석 프로젝트를 **아실(asil.kr) 스타일의
Streamlit 웹 대시보드**로 전환한 프로토타입입니다.

## 주요 기능

| 페이지 | 내용 | 사용 데이터 |
|--------|------|-------------|
| 🗺️ 지도분석 | 전국 시군구 가격 증감률 Choropleth 지도 | 감정원 평균매매/전세가 + GeoJSON |
| 📈 가격분석 | 지역 선택 → 매매/전세 시계열 + 연도별 증감률 | 감정원 평균가격 |
| 🔍 수요분석 | 4가지 조건 기반 수요 과잉 지역 자동 선별 | 감정원 매매/전세 |
| 🏫 학군·일자리 | 특목고 진학률·학원·세대수 vs 집값 상관관계 + 서울 학군 지도 | 졸업생 진로·학원·세대수·학교 위경도 |

## 설치 및 실행

```bash
# 1. 패키지 설치
pip install -r requirements.txt

# 2. (선택) 실거래가 API 키 설정 — 국토교통부 실시간 데이터용
cp .env.example .env
# .env 파일을 열어 data.go.kr에서 발급받은 "일반 인증키(Decoding)" 입력

# 3. 앱 실행
streamlit run app.py
```

브라우저에서 `http://localhost:8501` 로 접속합니다.

## 디렉토리 구조

```
├── app.py                  # 홈 (랜딩 페이지)
├── pages/                  # Streamlit 멀티페이지
│   ├── 1_🗺️_지도분석.py
│   ├── 2_📈_가격분석.py
│   ├── 3_🔍_수요분석.py
│   └── 4_🏫_학군_일자리.py
├── utils/
│   ├── data_loader.py      # 전처리 함수(노트북 이식) + @st.cache_data 캐싱
│   └── api_client.py       # 국토교통부 실거래가 공공 API 클라이언트
├── 데이터/                 # 원본 엑셀/GeoJSON 데이터
└── requirements.txt
```

## 데이터 출처 및 최신화

본 프로토타입은 저장소에 포함된 2018~2019년 데이터를 사용합니다.
최신 데이터로 갱신하려면 아래에서 받아 `데이터/` 폴더의 파일을 교체하세요.

| 데이터 | 확보처 |
|--------|--------|
| 아파트 실거래가 (실시간) | [국토교통부 공공 API](https://www.data.go.kr/data/15126468/openapi.do) |
| 감정원 평균 매매/전세가 | [한국부동산원 R-ONE](https://www.reb.or.kr/r-one) |
| KB 주택가격지수 | [KB부동산 데이터허브](https://data.kbland.kr/) |
| 행정구역 GeoJSON | [공공데이터포털 시군구 경계](https://www.data.go.kr/data/15125045/fileData.do) |
| 학교 위경도 | [학교알리미 Open API](https://www.schoolinfo.go.kr/) |
| 세대수 / 고용통계 | [통계청 KOSIS](https://kosis.kr/openapi/) |

> ⚠️ KB 주택가격지수 원본(.xls)은 `xlwings`(Excel COM)에 의존하여 서버/Linux에서
> 직접 열 수 없습니다. 본 앱은 동일 구조의 감정원 평균가격(xlsx)을 사용합니다.

## 국토교통부 실거래가 API

- 엔드포인트: `http://apis.data.go.kr/1613000/RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev`
- 파라미터: `LAWD_CD`(법정동코드 5자리), `DEAL_YMD`(YYYYMM), `serviceKey`
- 사용 예:

```python
from utils.api_client import fetch_apt_trade
df = fetch_apt_trade("11680", "202501")  # 강남구 2025년 1월 거래
```
