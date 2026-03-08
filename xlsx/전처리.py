#%%
import pandas as pd
import numpy as np

# ────────────────────────────────────────────────────────────────────────────────
# 1. 데이터 불러오기 & 기본 전처리
# ────────────────────────────────────────────────────────────────────────────────
file_path = "C://Users//hera5//Desktop//4 June//set.xlsx"
df_raw = pd.read_excel(file_path, skiprows=2)

df_raw['Date'] = pd.to_datetime(df_raw.iloc[:, 0])
df_raw = df_raw.drop(columns=[df_raw.columns[0]])

# ────────────────────────────────────────────────────────────────────────────────
# 2. ETF별 [Price, MarketCap, PBR] 추출
# ────────────────────────────────────────────────────────────────────────────────
etf_groups = [df_raw.columns[i:i+3] for i in range(0, len(df_raw.columns), 3)]
valid_groups = [g for g in etf_groups if len(g) == 3]
valid_names  = [g[0].split()[1] if " " in g[0] else g[0] for g in valid_groups]

records = []
for name, cols in zip(valid_names, valid_groups):
    tmp = df_raw[['Date'] + list(cols)].copy()
    tmp.columns = ['Date', 'Price', 'MarketCap', 'PBR']
    tmp['ETF'] = name
    records.append(tmp)

df_all = pd.concat(records).dropna(subset=['MarketCap', 'PBR']).sort_values('Date')

# ────────────────────────────────────────────────────────────────────────────────
# 3. 월말(마지막 거래일) 기준 시가총액·PBR 분위수 분류
# ────────────────────────────────────────────────────────────────────────────────
df_all['YearMonth'] = df_all['Date'].dt.to_period('M')
month_ends = df_all.groupby('YearMonth')['Date'].max().sort_values().tolist()

monthly = []
for dt in month_ends:
    snap = df_all.loc[df_all['Date'] == dt].copy()
    snap['MarketCap'] = pd.to_numeric(snap['MarketCap'], errors='coerce')
    snap['PBR']       = pd.to_numeric(snap['PBR'],       errors='coerce')
    snap = snap.dropna(subset=['MarketCap', 'PBR'])
    if len(snap) >= 6:
        snap['SizeGroup'] = pd.qcut(snap['MarketCap'], 2, labels=['Small', 'Big'])
        snap['PBRGroup']  = pd.qcut(snap['PBR'], [0, .3, .7, 1.0], labels=['High', 'Mid', 'Low'])
        snap['MonthEnd']  = dt
        monthly.append(snap[['MonthEnd', 'ETF', 'MarketCap', 'PBR',
                             'SizeGroup', 'PBRGroup']])

classification_df = pd.concat(monthly).reset_index(drop=True)

# ────────────────────────────────────────────────────────────────────────────────
# 4. 2-단 헤더 Pivot (ETF 위, ①②③④ 아래)
# ────────────────────────────────────────────────────────────────────────────────
sub_map = {'MarketCap': 'Cap',        # ① 시가총액
           'PBR'      : 'PBR',        # ② PBR
           'SizeGroup': 'SizeGroup',        # ③ SizeGroup
           'PBRGroup' : 'PBRGroup'}        # ④ PBRGroup

long_df = classification_df.melt(
    id_vars=['MonthEnd', 'ETF'],
    value_vars=['MarketCap', 'PBR', 'SizeGroup', 'PBRGroup'],
    var_name='Sub', value_name='Value'
)
long_df['Sub'] = long_df['Sub'].map(sub_map)

pivot_df = (long_df
            .pivot(index='MonthEnd', columns=['ETF', 'Sub'], values='Value')
            .sort_index(axis=1, level=0))

# ────────────────────────────────────────────────────────────────────────────────
# 5. 저장
# ────────────────────────────────────────────────────────────────────────────────
pivot_df.to_excel("C://Users//hera5//Desktop//classified_etf_pivot_2level.xlsx")
print("✅ 완성 파일 저장:", "C://Users//hera5//Desktop//classified_etf_pivot_2level.xlsx")

# ────────────────────────────────────────────────────────────────────────────────
#%%

import pandas as pd

# ───────────────────────────────────────────────────
# 0) 사전 확인 및 전제
# ───────────────────────────────────────────────────
# • raw_data.xlsx 파일의 첫 번째 행(Row 1)에는 컬럼명이 들어 있습니다.
#   예: ["Symbol Name", "K-이노베이션 지수", "올라운드 가치주 지수", "밸류알파 지수", …]
# • 두 번째 행(Row 2)부터 실제 데이터가 들어있습니다.
#   A열("Symbol Name")에는 날짜(예: 2017-08-16), B열 이하는 ETF₁ 지수(예: 1,258.68) 등으로 이어집니다.
# • 이 예제에서는 “Symbol Name” 열 이름을 이용해 날짜 파싱(parse_dates)하고,
#   나머지 모든 열명을 “ETF 이름”으로 간주합니다.
#
# 만약 파일에 불필요한 빈 행이 더 있으면, read_excel() 시 skiprows 인자를 적절히 조정하세요.
# 예를 들어, 실제 컬럼명이 Row 2에 있을 때는 header=1, skiprows=0 등을 사용해야 합니다.
# 이 코드는 “컬럼명이 Row 1에 있고, Row 2부터 데이터가 시작”된다는 전제입니다.


# ───────────────────────────────────────────────────
# 1) 원본 엑셀 파일 불러오기 (“Symbol Name” 열을 parse_dates로 설정)
# ───────────────────────────────────────────────────
input_path = "C://Users//hera5//Desktop//4 June//종가지수.xlsx"  # <- 실제 파일 경로/이름으로 변경하세요

# header=0 (첫 번째 행을 컬럼명으로 사용), parse_dates로 “Symbol Name”을 datetime으로 읽음
df_raw = pd.read_excel(
    input_path,
    header=0,
    parse_dates=["Symbol Name"],
    engine="openpyxl"
)
df_raw.rename(columns={"Symbol Name": "Date"}, inplace=True)

# ───────────────────────────────────────────────────
# 2) Wide → Long 변환 (ETF, Close 형태로)
# ───────────────────────────────────────────────────
df_long = df_raw.melt(
    id_vars=["Date"],
    value_vars=[c for c in df_raw.columns if c != "Date"],
    var_name="ETF",
    value_name="Close"
)

# ───────────────────────────────────────────────────
# 3) 월말 거래일(YearMonth) 추출
# ───────────────────────────────────────────────────
df_long["YearMonth"] = df_long["Date"].dt.to_period("M")
last_trading = df_long.groupby(["ETF", "YearMonth"])["Date"].transform("max")
df_monthend = df_long[df_long["Date"] == last_trading].copy()
df_monthend.sort_values(["ETF", "Date"], inplace=True)
df_monthend.reset_index(drop=True, inplace=True)

# ───────────────────────────────────────────────────
# 4) 로그월간수익률(Log Monthly Return) 계산
# ───────────────────────────────────────────────────
#   산술수익률: pct_change() → (P_t / P_{t-1} - 1)
#   로그수익률: np.log(P_t) - np.log(P_{t-1})

df_monthend["LogReturn"] = (
    df_monthend
    .groupby("ETF")["Close"]
    .apply(lambda x: np.log(x).diff())   # 로그수익률 계산 (첫 월은 NaN)
)

# 만약 첫 행 NaN을 제거하고 싶으면 아래 주석 해제:
# df_monthend = df_monthend.dropna(subset=["LogReturn"]).copy()

# ───────────────────────────────────────────────────
# 5) 결과 엑셀로 저장
# ───────────────────────────────────────────────────
output_path = "etf_monthend_prices_logreturns.xlsx"

with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
    df_monthend.to_excel(writer, sheet_name="MonthEnd_Log", index=False)

print(f"▶ 월말 종가와 월간 로그수익률이 '{output_path}' 파일에 저장되었습니다.")
# %%
