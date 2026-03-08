#%% 1. 데이터 로드 및 컬럼 정리
import pandas as pd
import numpy as np
import statsmodels.api as sm

# 1.1 Excel 파일 로드 (두 행 헤더)
df_raw = pd.read_excel(
    r"C://Users//hera5//Desktop//4 June//set1.xlsx",
    header=[0, 1]
)

# 1.2 MultiIndex 컬럼을 단일 레벨로 변환
new_cols = []
for col in df_raw.columns:
    if col[0] == "Symbol Name":
        new_cols.append("Date")
    else:
        new_cols.append(f"{col[0].strip()}_{col[1].strip()}")
df_raw.columns = new_cols
df_raw.columns = [col.replace(" ", "").strip() for col in df_raw.columns]

# 1.3 Date 컬럼을 datetime으로 변환 후 인덱스로 설정
df_raw["Date"] = pd.to_datetime(df_raw["Date"])
df_raw.set_index("Date", inplace=True)


#%% 2. 월말 데이터 추출 및 변수 식별
# 2.1 월말(마지막 거래일) 관측값만 선택
df_monthly = df_raw.resample("M").last()

# 2.2 각 ETF의 종가지수, 시가총액, PBR 컬럼 식별
price_cols = [c for c in df_monthly.columns if c.endswith("종가지수(포인트)")]
mcap_cols  = [c for c in df_monthly.columns if c.endswith("시가총액")]
pbr_cols   = [c for c in df_monthly.columns if c.endswith("PBR")]
liquidity_cols= [c for c in df_monthly.columns if c.endswith("거래량")]

# 2.3 ETF 이름 리스트 추출 
etfs = [c.rsplit("_", 1)[0].replace(" ", "") for c in price_cols]

#%% 3. 월별 로그수익률 계산 및 그룹 변수 생성
# 3.1 가격 기반 로그수익률
price_monthly = df_monthly[price_cols]
log_price     = np.log(price_monthly)
returns       = log_price.diff()
returns.columns = [c.replace("종가지수(포인트)", "Return") for c in returns.columns]

# 3.2 PBR 그룹(Value / Neutral / Growth) (30/40/30 기준)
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

# 3.2.1 PBR 컬럼명 변경
pbr_group.columns = [c.replace("PBR", "PBRGroup") for c in pbr_group.columns]
pbr_group.columns = [col.replace(" ", "") for col in pbr_group.columns]

# 3.3 Size 그룹(Small / Big)
mcap_values = df_monthly[mcap_cols]
size_group  = pd.DataFrame(index=mcap_values.index, columns=mcap_cols)

for dt in mcap_values.index:
    row = mcap_values.loc[dt].dropna()
    ranks = row.rank(method="first")  
    threshold = len(row) / 2
    for col in mcap_cols:
        size_group.at[dt, col] = "Small" if ranks[col] <= threshold else "Big"

# 3.3.1 Size 컬럼명 변경
size_group.columns = [c.replace("시가총액", "SizeGroup") for c in size_group.columns]
size_group.columns = [col.replace(" ", "") for col in size_group.columns]



#3.4.1 거래량 그룹(High/Low)
liquidity_values = df_monthly[liquidity_cols]
liquidity_group  = pd.DataFrame(index=liquidity_values.index, columns=liquidity_cols)

for dt in liquidity_values.index:
    row = liquidity_values.loc[dt].dropna()
    ranks = row.rank(method="first")  
    threshold = len(row) / 2
    for col in liquidity_cols:
        liquidity_group.at[dt, col] = "Low" if ranks[col] <= threshold else "High"

liquidity_group.columns = [c.replace("거래량", "LiquidityGroup") for c in liquidity_group.columns]
liquidity_group.columns = [col.replace(" ", "") for col in liquidity_group.columns]

#%% 4. 시장 수익률 및 베타 계산
# 4.1 시장 지수 로그수익률 계산 (예: MKF500 ETF 사용)
market_price = df_monthly["MKF500_종가지수(포인트)"]
market_log   = np.log(market_price)
market_ret   = market_log.diff()

# 4.2 월별 무위험 수익률 정의
rf_monthly = 0.0258 / 12

# 4.3 ETF 및 시장의 초과수익
returns_excess = returns.sub(rf_monthly)
market_excess  = market_ret - rf_monthly
market_excess.name = "MarketReturn"

# 4.4 시장 베타 계산 (Time-Series 회귀)
betas = {}
for etf in etfs:
    ret_col = f"{etf}_Return"
    ser_ret = returns_excess[ret_col]
    df_reg  = pd.concat([ser_ret, market_excess], axis=1).dropna()
    if df_reg.shape[0] < 2:
        continue
    X = sm.add_constant(df_reg["MarketReturn"])
    y = df_reg[ret_col]
    model = sm.OLS(y, X).fit()
    betas[etf] = model.params["MarketReturn"]

beta_series = pd.Series(betas)


#%% 5. 2×3 포트폴리오 생성 및 팩터 계산 (SMB / VMG / MarketExcess)
# 5.1 Long-format 데이터 생성 (Factor 계산용)
records = []
for etf in etfs:
    return_ser  = returns[f"{etf}_Return"]
    pbrgrp_ser  = pbr_group[f"{etf}_PBRGroup"]
    sizegrp_ser = size_group[f"{etf}_SizeGroup"]
    liquiditygrp_ser = liquidity_group[f"{etf}_LiquidityGroup"]

    df_tmp = pd.DataFrame({
        "Date":      df_monthly.index,
        "Return":    return_ser.values,
        "PBRGroup":  pbrgrp_ser.values,
        "SizeGroup": sizegrp_ser.values,
        "LiquidityGroup": liquiditygrp_ser.values
    })
    df_tmp["ETF"]  = etf
    records.append(df_tmp)

df_long = pd.concat(records, ignore_index=True).dropna(subset=["Return", "PBRGroup", "SizeGroup", "LiquidityGroup"])

# 5.2 2×3×2 포트폴리오 평균수익률 계산
portfolios = df_long.pivot_table(
    index="Date",
    columns=["SizeGroup", "PBRGroup", "LiquidityGroup"],
    values="Return",
    aggfunc="mean"
).sort_index(axis=1)


small_df = portfolios.xs("Small", level=0, axis=1)  
big_df   = portfolios.xs("Big",   level=0, axis=1) 

high_df  = portfolios.xs("High",  level=2, axis=1)  
low_df   = portfolios.xs("Low",   level=2, axis=1)  

small_value  = small_df["Value"].mean(axis=1) 
big_value    = big_df["Value"].mean(axis=1)    

small_growth = small_df["Growth"].mean(axis=1)  
big_growth   = big_df["Growth"].mean(axis=1)  

SMB = small_df.mean(axis=1) - big_df.mean(axis=1)
VMG = 0.5 * ((small_value + big_value) - (small_growth + big_growth))
HML = high_df.mean(axis=1) - low_df.mean(axis=1)


factors = pd.DataFrame({
    "MarketExcess": market_excess,
    "SMB":          SMB,          
    "VMG":          VMG,            
    "HML":          HML             
}).dropna()

#%%
factor_corr = factors[["MarketExcess","SMB","VMG","HML"]].corr()
print("요인 간 상관계수 매트릭스")
print(factor_corr)

#%% 6. 회귀 (MKT, SMB, VMG 로딩 추정)

# 6.1 원본 df(월별 수익률) 인덱스 설정
df_returns = returns.copy()
df_returns.index.name = "Date"

# 6.2 MKT + SMB + VMG + HML 회귀
results_MKT_SMB_VMG_HML = []
for etf in etfs:
    y       = df_returns[f"{etf}_Return"] - rf_monthly
    df_join = pd.concat([y.rename("y"), factors], axis=1).dropna()
    if len(df_join) < 12:
        continue

    X     = sm.add_constant(df_join[["MarketExcess", "SMB", "VMG", "HML"]])
    model = sm.OLS(df_join["y"], X).fit()
    results_MKT_SMB_VMG_HML.append({
        "ETF":      etf,
        "Alpha":    model.params["const"],
        "MKT_load": model.params["MarketExcess"],
        "SMB_load": model.params["SMB"],
        "VMG_load": model.params["VMG"],
        "HML_load": model.params["HML"],
        "Alpha_p":  model.pvalues["const"],
        "MKT_p":    model.pvalues["MarketExcess"],
        "SMB_p":    model.pvalues["SMB"],
        "VMG_p":    model.pvalues["VMG"],
        "HML_p":    model.pvalues["HML"],
        "R2":       model.rsquared
    })

df_MKT_SMB_VMG_HML = pd.DataFrame(results_MKT_SMB_VMG_HML)
print(df_MKT_SMB_VMG_HML)


#%% 6.3. MKT + SMB 회귀
results_MKT_SMB = []
for etf in etfs:
    y       = df_returns[f"{etf}_Return"] - rf_monthly
    df_join = pd.concat([y.rename("y"), factors[["MarketExcess", "SMB"]]], axis=1).dropna()
    if len(df_join) < 12:
        continue

    X     = sm.add_constant(df_join[["MarketExcess", "SMB"]])
    model = sm.OLS(df_join["y"], X).fit()
    results_MKT_SMB.append({
        "ETF":      etf,
        "Alpha":    model.params["const"],
        "MKT_load": model.params["MarketExcess"],
        "SMB_load": model.params["SMB"],
        "Alpha_p":  model.pvalues["const"],
        "MKT_p":    model.pvalues["MarketExcess"],
        "SMB_p":    model.pvalues["SMB"],
        "R2":       model.rsquared
    })

df_MKT_SMB = pd.DataFrame(results_MKT_SMB)
print(df_MKT_SMB)

#%% 6.4 MKT + VMG 회귀
results_MKT_VMG = []
for etf in etfs:
    y       = df_returns[f"{etf}_Return"] - rf_monthly
    df_join = pd.concat([y.rename("y"), factors[["MarketExcess", "VMG"]]], axis=1).dropna()
    if len(df_join) < 12:
        continue

    X     = sm.add_constant(df_join[["MarketExcess", "VMG"]])
    model = sm.OLS(df_join["y"], X).fit()
    results_MKT_VMG.append({
        "ETF":      etf,
        "Alpha":    model.params["const"],
        "MKT_load": model.params["MarketExcess"],
        "VMG_load": model.params["VMG"],
        "Alpha_p":  model.pvalues["const"],
        "MKT_p":    model.pvalues["MarketExcess"],
        "VMG_p":    model.pvalues["VMG"],
        "R2":       model.rsquared
    })

df_MKT_VMG = pd.DataFrame(results_MKT_VMG)
print(df_MKT_VMG)

#%% 6.5 MKT + HML 회귀
results_MKT_HML = []
for etf in etfs:
    y       = df_returns[f"{etf}_Return"] - rf_monthly
    df_join = pd.concat([y.rename("y"), factors[["MarketExcess", "HML"]]], axis=1).dropna()
    if len(df_join) < 12:
        continue

    X     = sm.add_constant(df_join[["MarketExcess", "HML"]])
    model = sm.OLS(df_join["y"], X).fit()
    results_MKT_HML.append({
        "ETF":      etf,
        "Alpha":    model.params["const"],
        "MKT_load": model.params["MarketExcess"],
        "HML_load": model.params["HML"],
        "Alpha_p":  model.pvalues["const"],
        "MKT_p":    model.pvalues["MarketExcess"],
        "HML_p":    model.pvalues["HML"],
        "R2":       model.rsquared
    })

df_MKT_HML = pd.DataFrame(results_MKT_HML)
print(df_MKT_HML)

#%% 6.6 SMB + VMG 회귀
results_SMB_VMG = []
for etf in etfs:
    y       = df_returns[f"{etf}_Return"] - rf_monthly
    df_join = pd.concat([y.rename("y"), factors[["SMB", "VMG"]]], axis=1).dropna()
    if len(df_join) < 12:
        continue

    X     = sm.add_constant(df_join[["SMB", "VMG"]])
    model = sm.OLS(df_join["y"], X).fit()
    results_SMB_VMG.append({
        "ETF":      etf,
        "Alpha":    model.params["const"],
        "SMB_load": model.params["SMB"],
        "VMG_load": model.params["VMG"],
        "Alpha_p":  model.pvalues["const"],
        "SMB_p":    model.pvalues["SMB"],
        "VMG_p":    model.pvalues["VMG"],
        "R2":       model.rsquared
    })

df_SMB_VMG = pd.DataFrame(results_SMB_VMG)
print(df_SMB_VMG)

#%% 6.7 SMB + HML 회귀
results_SMB_HML = []
for etf in etfs:
    y       = df_returns[f"{etf}_Return"] - rf_monthly
    df_join = pd.concat([y.rename("y"), factors[["SMB", "HML"]]], axis=1).dropna()
    if len(df_join) < 12:
        continue

    X     = sm.add_constant(df_join[["SMB", "HML"]])
    model = sm.OLS(df_join["y"], X).fit()
    results_SMB_HML.append({
        "ETF":      etf,
        "Alpha":    model.params["const"],
        "SMB_load": model.params["SMB"],
        "HML_load": model.params["HML"],
        "Alpha_p":  model.pvalues["const"],
        "SMB_p":    model.pvalues["SMB"],
        "HML_p":    model.pvalues["HML"],
        "R2":       model.rsquared
    })

df_SMB_HML = pd.DataFrame(results_SMB_HML)
print(df_SMB_HML)

#%% 6.8 VMG + HML 회귀
results_VMG_HML = []
for etf in etfs:
    y       = df_returns[f"{etf}_Return"] - rf_monthly
    df_join = pd.concat([y.rename("y"), factors[["VMG", "HML"]]], axis=1).dropna()
    if len(df_join) < 12:
        continue

    X     = sm.add_constant(df_join[["VMG", "HML"]])
    model = sm.OLS(df_join["y"], X).fit()
    results_VMG_HML.append({
        "ETF":      etf,
        "Alpha":    model.params["const"],
        "VMG_load": model.params["VMG"],
        "HML_load": model.params["HML"],
        "Alpha_p":  model.pvalues["const"],
        "VMG_p":    model.pvalues["VMG"],
        "HML_p":    model.pvalues["HML"],
        "R2":       model.rsquared
    })

df_VMG_HML = pd.DataFrame(results_VMG_HML)
print(df_VMG_HML)

#%% 6.9 SMB + VMG + HML 회귀
results_SMB_VMG_HML = []
for etf in etfs:
    y       = df_returns[f"{etf}_Return"] - rf_monthly
    df_join = pd.concat([y.rename("y"), factors[["SMB", "VMG", "HML"]]], axis=1).dropna()
    if len(df_join) < 12:
        continue

    X     = sm.add_constant(df_join[["SMB", "VMG", "HML"]])
    model = sm.OLS(df_join["y"], X).fit()
    results_SMB_VMG_HML.append({
        "ETF":      etf,
        "Alpha":    model.params["const"],
        "SMB_load": model.params["SMB"],
        "VMG_load": model.params["VMG"],
        "HML_load": model.params["HML"],
        "Alpha_p":  model.pvalues["const"],
        "SMB_p":    model.pvalues["SMB"],
        "VMG_p":    model.pvalues["VMG"],
        "HML_p":    model.pvalues["HML"],
        "R2":       model.rsquared
    })

df_SMB_VMG_HML = pd.DataFrame(results_SMB_VMG_HML)
print(df_SMB_VMG_HML)
# %%
def prefix_columns(df, prefix, load_cols, p_cols, r2_col="R2", alpha_col="Alpha"):

    df2 = df.set_index("ETF").copy()
    
    # 1. Alpha
    df2.rename(columns={alpha_col: f"{prefix}_Alpha"}, inplace=True)
    
    # 2. 각 팩터 로딩
    for col in load_cols:
        df2.rename(columns={col: f"{prefix}_{col}"}, inplace=True)
    
    # 3. 각 팩터 p-value
    for col in p_cols:
        df2.rename(columns={col: f"{prefix}_{col}"}, inplace=True)
    
    # 4. R2
    df2.rename(columns={r2_col: f"{prefix}_{r2_col}"}, inplace=True)
    
    return df2

df1 = prefix_columns(
    df_MKT_SMB,
    prefix   = "MKT_SMB",
    load_cols= ["MKT_load", "SMB_load"],
    p_cols   = ["MKT_p",    "SMB_p"],
    r2_col   = "R2",
    alpha_col= "Alpha"
)

df2 = prefix_columns(
    df_MKT_VMG,
    prefix   = "MKT_VMG",
    load_cols= ["MKT_load", "VMG_load"],
    p_cols   = ["MKT_p",    "VMG_p"],
    r2_col   = "R2",
    alpha_col= "Alpha"
)

df3 = prefix_columns(
    df_MKT_HML,
    prefix   = "MKT_HML",
    load_cols= ["MKT_load", "HML_load"],
    p_cols   = ["MKT_p",    "HML_p"],
    r2_col   = "R2",
    alpha_col= "Alpha"
)

df4 = prefix_columns(
    df_SMB_VMG,
    prefix   = "SMB_VMG",
    load_cols= ["SMB_load", "VMG_load"],
    p_cols   = ["SMB_p",    "VMG_p"],
    r2_col   = "R2",
    alpha_col= "Alpha"
)

df5 = prefix_columns(
    df_SMB_HML,
    prefix   = "SMB_HML",
    load_cols= ["SMB_load", "HML_load"],
    p_cols   = ["SMB_p",    "HML_p"],
    r2_col   = "R2",
    alpha_col= "Alpha"
)

df6 = prefix_columns(
    df_VMG_HML,
    prefix   = "VMG_HML",
    load_cols= ["VMG_load", "HML_load"],
    p_cols   = ["VMG_p",    "HML_p"],
    r2_col   = "R2",
    alpha_col= "Alpha"
)

df7 = prefix_columns(
    df_SMB_VMG_HML,
    prefix   = "SMB_VMG_HML",
    load_cols= ["SMB_load", "VMG_load", "HML_load"],
    p_cols   = ["SMB_p",    "VMG_p",    "HML_p"],
    r2_col   = "R2",
    alpha_col= "Alpha"
)

df8 = prefix_columns(
    df_MKT_SMB_VMG_HML, 
    prefix    = "MKT_SMB_VMG_HML", 
    load_cols = ["MKT_load", "SMB_load", "VMG_load", "HML_load"],
    p_cols    = ["MKT_p",    "SMB_p",    "VMG_p",    "HML_p"],
    r2_col    = "R2",
    alpha_col = "Alpha"
)


merged = pd.concat(
    [df1, df2, df3, df4, df5, df6, df7, df8],
    axis=1,
    join="outer"   
)
merged = merged.reset_index()

# %%
dfs = {
    "MKT_SMB":         df_MKT_SMB.set_index("ETF"),
    "MKT_VMG":         df_MKT_VMG.set_index("ETF"),
    "MKT_HML":         df_MKT_HML.set_index("ETF"),
    "SMB_VMG":         df_SMB_VMG.set_index("ETF"),
    "SMB_HML":         df_SMB_HML.set_index("ETF"),
    "VMG_HML":         df_VMG_HML.set_index("ETF"),
    "SMB_VMG_HML":     df_SMB_VMG_HML.set_index("ETF"),
    "MKT_SMB_VMG_HML": df_MKT_SMB_VMG_HML.set_index("ETF")
}

# (2) MultiIndex 컬럼 생성: 상위 레벨은 'Regression', 하위 레벨은 'Metric'
merged_multi = pd.concat(dfs, axis=1)
merged_multi.columns.names = ["Regression", "Metric"]

# (3) ETF를 일반 컬럼으로 되돌리기
merged_multi = merged_multi.reset_index()

pd.set_option("display.max_rows", None)
pd.set_option("display.max_columns", None)

pd.set_option("display.width", 2000)
pd.set_option("display.max_colwidth", None)

print(merged_multi)
# %%
