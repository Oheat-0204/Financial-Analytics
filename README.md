# 금융애널리틱스 (Financial Analytics) 실습 및 과제

이 저장소는 **금융애널리틱스** 수업에서 진행한 파이썬 기반의 금융 데이터 분석 실습 자료와 과제물들을 정리한 공간입니다. 주로 주식 및 ETF 데이터를 활용하여 요인 모델(Factor Model), 성과 평가, 데이터 전처리 등을 수행하였습니다.

## 📌 주요 분석 내용

### 1. 데이터 전처리 및 탐색적 데이터 분석 (EDA)
- **MultiIndex 데이터 처리**: Excel의 복합 헤더(Symbol Name, 종가, 시가총액, PBR 등)를 Pandas를 활용해 단일 레벨로 변환 및 정제
- **수익률 계산**: 일별 데이터를 월말(Month-end) 데이터로 리샘플링하고, 로그 수익률(Log Return) 산출
- **결측치 및 이상치 처리**: 금융 데이터의 특성에 따른 데이터 클리닝

### 2. 자산 가격 결정 모델 및 요인 분석
- **CAPM (Capital Asset Pricing Model)**: 시장 포트폴리오(S&P 500 등) 대비 개별 펀드의 베타 및 알파 분석
- **Fama-French 3요인 모델**: 시가총액(Size)과 PBR(Value) 기준의 2x3 포트폴리오 구성 및 팩터 로딩(Factor Loading) 추정
- **Fama-MacBeth 회귀분석**: 횡단면 회귀분석을 통한 위험 프리미엄 추정

### 3. 성과 평가 및 가설 검정
- **가설 검정**: t-검정(t-test)을 통한 펀드의 초과 수익률 유의성 검증
- **팩터 회귀**: 다양한 팩터(SMB, HML 등)를 활용한 개별 자산의 수익률 설명력 분석

## 📂 파일 구조

```text
.
├── 과제 2.py               # 데이터 전처리 및 기본 수익률 분석
├── 과제 4.py               # 팩터 회귀분석 실습
├── 과제3.ipynb             # CAPM 및 가설 검정 (Jupyter Notebook)
├── 코드 정리본.py           # 수업 중 다룬 주요 코드 통합본
├── 팩터회귀.py             # Fama-French 팩터 생성 및 회귀분석 스크립트
├── HW03.김태호.py          # 3차 과제 제출본
├── xlsx/                   # 분석에 사용된 데이터셋 및 결과물 (Excel)
│   ├── fama_macbeth_result.xlsx   # Fama-MacBeth 회귀 결과
│   ├── ff3_loading_results.xlsx   # Fama-French 3요인 로딩 결과
│   └── ...
└── ...
```

## 🛠 기술 스택
- **Language**: Python 3.x
- **Libraries**: 
  - `pandas`, `numpy`: 데이터 핸들링 및 수치 계산
  - `statsmodels`: 회귀분석 및 통계 모델링
  - `scipy`: 통계적 가설 검정
  - `openpyxl`: Excel 파일 입출력

## 📈 학습 포인트
- 금융 데이터의 시계열적 특성 이해 및 리샘플링 기법 숙달
- 퀀트 투자 전략의 기초가 되는 팩터 모델의 구현 프로세스 습득
- 통계적 유의성을 바탕으로 한 자산 성과 평가 방법론 이해
