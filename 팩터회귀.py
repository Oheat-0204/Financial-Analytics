#%% 1. 데이터 로드 및 컬럼 정리
import pandas as pd
import numpy as np
import statsmodels.api as sm

# 1.1 Excel 파일 로드 (두 행 헤더)
df_raw = pd.read_excel(
    r"C://Users//hera5//Desktop//4 June//set.xlsx",
    header=[0, 1]
)

#%% 2. Flatten the MultiIndex columns into single‐level names
new_cols = []
for col in df_raw.columns:
    if col[0] == "Symbol Name":
        new_cols.append("Date")
    else:
        new_cols.append(f"{col[0].strip()}_{col[1].strip()}")
df_raw.columns = new_cols
df_raw.columns = [col.replace(" ", "").strip() for col in df_raw.columns]

#%% 3. Convert the Date column to datetime and set it as the index
df_raw["Date"] = pd.to_datetime(df_raw["Date"])
df_raw.set_index("Date", inplace=True)

#%% 4. Select only month-end (last trading day of each month) observations
df_monthly = df_raw.resample("M").last()

#%% 5. Identify which columns correspond to each ETF’s price, market-cap, and PBR
price_cols = [c for c in df_monthly.columns if c.endswith("종가지수(포인트)")]
mcap_cols  = [c for c in df_monthly.columns if c.endswith("시가총액")]
pbr_cols   = [c for c in df_monthly.columns if c.endswith("PBR")]

# Extract the list of ETF names from those price columns
# ETF 이름 추출 시 공백 제거
etfs = [c.rsplit("_", 1)[0].replace(" ", "") for c in price_cols]

#%% 6. Compute each ETF’s monthly log return
price_monthly = df_monthly[price_cols]
log_price     = np.log(price_monthly)
returns       = log_price.diff()
returns.columns = [c.replace("종가지수(포인트)", "Return") for c in returns.columns]

#%% 7. Create a DataFrame of PBR groups (Value / Neutral / Growth) by 30/40/30 percentile each month
pbr_values = df_monthly[pbr_cols]
pbr_group  = pd.DataFrame(index=pbr_values.index, columns=pbr_cols)

for dt in pbr_values.index:
    row = pbr_values.loc[dt]
    q30 = row.quantile(0.30)
    q70 = row.quantile(0.70)
    for col in pbr_cols:
        val = row[col]
        if val <= q30:
            pbr_group.at[dt, col] = "Value"
        elif val > q70:
            pbr_group.at[dt, col] = "Growth"
        else:
            pbr_group.at[dt, col] = "Neutral"

# Rename PBR columns to reflect the group label
pbr_group.columns = [c.replace("PBR", "PBRGroup") for c in pbr_group.columns]
pbr_group.columns = [col.replace(" ", "") for col in pbr_group.columns]

#%% 8. Create a DataFrame of Size groups (Small / Big) by 50/50 median split each month
mcap_values = df_monthly[mcap_cols]
size_group  = pd.DataFrame(index=mcap_values.index, columns=mcap_values.columns)

for dt in mcap_values.index:
    row = mcap_values.loc[dt]
    med = row.median()
    for col in mcap_cols:
        val = row[col]
        size_group.at[dt, col] = "Small" if val <= med else "Big"

# Rename Size columns to reflect the group label
size_group.columns = [c.replace("시가총액", "SizeGroup") for c in size_group.columns]
size_group.columns = [col.replace(" ", "") for col in size_group.columns]

#%% 9. Compute the market’s monthly log return
market_price = df_monthly["allround_종가지수(포인트)"]
market_log   = np.log(market_price)
market_ret   = market_log.diff()
market_ret.name = "MarketReturn"

#%% 10. Define the monthly risk-free rate
rf_monthly = 0.0258 / 12

#%% 11. Compute excess returns for ETFs and for the market
returns_excess = returns.sub(rf_monthly)
market_excess  = market_ret - rf_monthly

#%% 12. Run a time-series regression for each ETF to estimate its market beta
betas = {}
for etf in etfs:
    ret_col = f"{etf}_Return"
    ser_ret = returns_excess[ret_col]
    df_reg  = pd.concat([ser_ret, market_excess], axis=1).dropna()
    X = sm.add_constant(df_reg["MarketReturn"])
    y = df_reg[ret_col]
    model = sm.OLS(y, X).fit()
    betas[etf] = model.params["MarketReturn"]

beta_series = pd.Series(betas)

#%% 13. Assemble a long‐format DataFrame with one row per (Date, ETF) containing:
#     MCap, Return, PBRGroup, SizeGroup, and the ETF’s Beta
dfs = []
for etf in etfs:
    # 13.1 MCap과 Return
    mcap_ser   = df_monthly.get(f"{etf}_시가총액", pd.Series(index=df_monthly.index, dtype=float))
    return_ser = returns.get(f"{etf}_Return", pd.Series(index=df_monthly.index, dtype=float))

    # 13.2 PBRGroup 컬럼이 없을 수 있으므로 안전하게 꺼내기
    pbr_col = f"{etf}_PBRGroup"
    if pbr_col in pbr_group.columns:
        pbrgrp_ser = pbr_group[pbr_col]
    else:
        pbrgrp_ser = pd.Series(index=df_monthly.index, dtype=object)  # 모두 NaN

    # 13.3 SizeGroup 컬럼도 마찬가지
    size_col = f"{etf}_SizeGroup"
    if size_col in size_group.columns:
        sizegrp_ser = size_group[size_col]
    else:
        sizegrp_ser = pd.Series(index=df_monthly.index, dtype=object)

    df_tmp = pd.DataFrame({
        "Date":      df_monthly.index,
        "MCap":      mcap_ser.values,
        "Return":    return_ser.values,
        "PBRGroup":  pbrgrp_ser.values,
        "SizeGroup": sizegrp_ser.values
    })
    df_tmp["ETF"]  = etf
    df_tmp["Beta"] = beta_series.get(etf, np.nan)

    dfs.append(df_tmp)

long_df = pd.concat(dfs, ignore_index=True).dropna(subset=["Return", "PBRGroup", "SizeGroup"])

#%% 14. Pivot to Wide Format (원형 유지, 단파일 I/O 없음)
pivot_df   = long_df[["Date", "ETF", "MCap", "Return", "PBRGroup", "SizeGroup", "Beta"]]
pivot_wide = pivot_df.pivot(index="Date", columns="ETF")
pivot_wide.columns = [f"{etf}_{col}" for col, etf in pivot_wide.columns]
etf_order = sorted(long_df["ETF"].unique())
var_order = ["MCap", "Return", "PBRGroup", "SizeGroup", "Beta"]
ordered_columns = [
    f"{etf}_{var}" for etf in etf_order for var in var_order
    if f"{etf}_{var}" in pivot_wide.columns
]
pivot_wide = pivot_wide[ordered_columns]
pivot_wide = pivot_wide.reset_index()
# (Excel I/O 없이 메모리에서 wide-format 사용 가능)

#%% 15. 2×3 포트폴리오 수익률 계산 및 팩터 생성
panel_df = long_df.copy()

portfolios = panel_df.pivot_table(
    index="Date",
    columns=["SizeGroup", "PBRGroup"],
    values="Return",
    aggfunc="mean"
).sort_index(axis=1, level=[0, 1])

small_df = portfolios.xs("Small", level=0, axis=1)
big_df   = portfolios.xs("Big",   level=0, axis=1)

SMB = small_df.mean(axis=1) - big_df.mean(axis=1)
HML = 0.5 * (
    (small_df["Value"] + big_df["Value"]) -
    (small_df["Growth"] + big_df["Growth"])
)

factors = pd.DataFrame({
    "MarketExcess": market_excess,
    "SMB": SMB,
    "HML": HML
}).dropna()

#%% 16. FF3 회귀 (MKT, SMB, HML 로딩 추정)
df_returns = returns.copy()
df_returns.index.name = "Date"

ff3_results = []
for etf in etfs:
    y = df_returns[f"{etf}_Return"] - rf_monthly
    df_join = pd.concat([y.rename("y"), factors], axis=1).dropna()
    if len(df_join) < 12:
        continue
    X = sm.add_constant(df_join[["MarketExcess", "SMB", "HML"]])
    model = sm.OLS(df_join["y"], X).fit()
    ff3_results.append({
        "ETF":        etf,
        "Alpha":      model.params["const"],
        "MKT_loading":model.params["MarketExcess"],
        "SMB_loading":model.params["SMB"],
        "HML_loading":model.params["HML"],
        "Alpha_p":    model.pvalues["const"],
        "MKT_p":      model.pvalues["MarketExcess"],
        "SMB_p":      model.pvalues["SMB"],
        "HML_p":      model.pvalues["HML"],
        "R2":         model.rsquared
    })

ff3_df = pd.DataFrame(ff3_results)
print(ff3_df)

#%% 17. 결과를 엑셀로 저장 (선택적)
# 필요 시 아래 주석을 해제하여 경로를 지정하세요.
# ff3_df.to_excel(r"C://Users//hera5//Desktop//4 June//ff3_loading_fullspec.xlsx", index=False)
