
#%% 과제 1 
import pandas as pd
import numpy as np
import statsmodels.formula.api as smf
import matplotlib.pyplot as plt
import koreanize_matplotlib

df = pd.read_excel("C://Users//hera5//Desktop//data_K200USD.xlsx") 
df['USDKRW_return'] = df['USD'].pct_change()
df['K200_return'] = df['K200'].pct_change()
df = df.dropna()

up = df[df['USDKRW_return'] > 0].copy()
down = df[df['USDKRW_return'] < 0].copy()

model_up = smf.ols('K200_return ~ USDKRW_return', data=up).fit()
model_down = smf.ols('K200_return ~ USDKRW_return', data=down).fit()

#%% 회귀계수 출력
print("USDKRW 상승 시 회귀계수 (기울기):", model_up.params['USDKRW_return'])
print("USDKRW 하락 시 회귀계수 (기울기):", model_down.params['USDKRW_return'])

#%% 시각화
x_up_line = np.linspace(up['USDKRW_return'].min(), up['USDKRW_return'].max(), 100)
y_up_pred = model_up.predict(pd.DataFrame({'USDKRW_return': x_up_line}))

x_down_line = np.linspace(down['USDKRW_return'].min(), down['USDKRW_return'].max(), 100)
y_down_pred = model_down.predict(pd.DataFrame({'USDKRW_return': x_down_line}))

plt.figure(figsize=(10, 6))

plt.scatter(up['USDKRW_return'], up['K200_return'], color='blue', alpha=0.6, label='상승')
plt.plot(x_up_line, y_up_pred, color='blue', linewidth=2)

plt.scatter(down['USDKRW_return'], down['K200_return'], color='red', alpha=0.6, label='하락')
plt.plot(x_down_line, y_down_pred, color='red', linewidth=2)

plt.xlabel("USDKRW Return")
plt.ylabel("K200 Return")
plt.title("USDKRW 상승/하락 시 회귀분석 및 회귀직선 ")
plt.legend()
plt.tight_layout()
plt.show()

#%% 
print(model_up.summary())

''' 환율 상승 국면에서 환율이 1% 상승하면 K200 수익률은 약 0.4896% 하락하며 음의 상관관계를 가지고 있습니다.
P-value는 0.004로 1% 유의수준에서 통계적으로 유의하나, R^2가 3.9%로 모형의 설명력이 매우 낮습니다. 
'''
#%%
print(model_down.summary())

''' 환율 하락 국면에서 환율이 1% 상승하면 K200 수익률은 약 0.4377% 하락하며 음의 상관관계를 가지고 있습니다.
P-value는 0.053로  통계적으로 유의하지 않으며, R^2가 3.9%로 모형의 설명력이 매우 낮습니다. '''
#%%
print("전체 관측치 수:", len(df))
print("환율 상승일 관측치 수:", len(up))
print("환율 하락일 관측치 수:", len(down))


# %% 과제 2 : K200 변동성 수준에 따른 USDKRW 회귀계수 

import pandas as pd
import numpy as np
import statsmodels.formula.api as smf
import matplotlib.pyplot as plt
import koreanize_matplotlib

#%% 데이터 불러오기 및 수익률 계산
df = pd.read_excel("C://Users//hera5//Desktop//data_K200USD.xlsx")
df['Date'] = pd.to_datetime(df['Date'])
df['USDKRW_return'] = df['USD'].pct_change()
df['K200_return'] = df['K200'].pct_change()
df = df[['Date', 'USDKRW_return', 'K200_return']].dropna()

# EWMA 변동성 계산 및 구간

lambda_ = 0.94
df['vol_ewma'] = df['K200_return'].ewm(alpha=1 - lambda_).std()
df = df.dropna()

threshold_high = df['vol_ewma'].quantile(0.5)
threshold_low  = df['vol_ewma'].quantile(0.5)

high_vol = df[df['vol_ewma'] >= threshold_high].copy()
low_vol  = df[df['vol_ewma'] <= threshold_low].copy()

model_high = smf.ols('USDKRW_return ~ K200_return', data=high_vol).fit()
model_low  = smf.ols('USDKRW_return ~ K200_return', data=low_vol).fit()

#%% 회귀계수 출력
print("고변동성 시기 회귀계수 (기울기):", model_high.params['K200_return'])
print("저변동성 시기 회귀계수 (기울기):", model_low.params['K200_return'])

#%% 시각화
plt.figure(figsize=(10, 6))

plt.scatter(high_vol['K200_return'], high_vol['USDKRW_return'], color='red', alpha=0.6, label='고변동성')
x_high = np.linspace(high_vol['K200_return'].min(), high_vol['K200_return'].max(), 100)
y_high = model_high.predict(pd.DataFrame({'K200_return': x_high}))
plt.plot(x_high, y_high, color='red', linewidth=2)

plt.scatter(low_vol['K200_return'], low_vol['USDKRW_return'], color='blue', alpha=0.6, label='저변동성')
x_low = np.linspace(low_vol['K200_return'].min(), low_vol['K200_return'].max(), 100)
y_low = model_low.predict(pd.DataFrame({'K200_return': x_low}))
plt.plot(x_low, y_low, color='blue', linewidth=2)

plt.xlabel("K200 Return")
plt.ylabel("USDKRW Return")
plt.title("EWMA 변동성 기준 (K200) 고/저 변동성 시기 USDKRW 회귀분석")
plt.legend()
plt.tight_layout()
plt.show()

''' 변동성이 보이는 군집현상을 반영하기 위하여 금융리스크관리 강의에서 배운 EWMA 모델을 활용하였으며,
이때 람다는 JPM이 RiskMatrix에서 제시한 0.94를 이용하였습니다.

변동성 구간의 경우 분위수(quantile)를 활용하여 상대적 분포를 반영하였으며,
상위 하위 각각 50%를 측정하여 고변동성 기간과 저변동성 기간 회귀계수의 차이를 관찰하고자 하였습니다.
'''

#%%
print(model_high.summary())
''' 코스피 주식 시장이 불안정할 때 (변동성이 높을 때) 주가가 1%로 오르면 환율이 0.1147% 하락합니다.
p-value는 0.00로 1% 유의수준에서 유의하나, 모형 설명력은 7.4%로 낮습니다. '''

#%%
print(model_low.summary())
'''코스피 주식 시장이 안정적인 때 (변동성이 낮을 때) 주가가 1%로 오르면 환율이 0.2130% 하락합니다.
p-value는 0.000로 1% 유의수준에서 유의하고, 모형 설명력은 18.5%로 변동성이 높을 때에 비하여 설명력이 상대적으로 높습니다.'''


#%% 추가 탐구 : S&P500의 변동성 정도에 따른 USDKRW 회귀계수
import pandas as pd
import numpy as np
import statsmodels.formula.api as smf
import matplotlib.pyplot as plt
import koreanize_matplotlib

df_usdkrw = pd.read_excel("C://Users//hera5//Desktop//data_K200USD.xlsx")
df_snp = pd.read_excel("C://Users//hera5//Desktop//capm.xlsx")

df_usdkrw['Date'] = pd.to_datetime(df_usdkrw['Date'])
df_snp['Date'] = pd.to_datetime(df_snp['Date'])

df_usdkrw['USDKRW_return'] = df_usdkrw['USD'].pct_change()
df_snp['SnP500_return'] = df_snp['SnP500'].pct_change()

df = pd.merge(df_usdkrw[['Date', 'USDKRW_return']],
              df_snp[['Date', 'SnP500_return']],
              on='Date', how='inner')
df = df.dropna()

# EWMA 변동성 계산(RiskMatrics 기준 lambda = 0.94) 및 구간 나누기
lambda_ = 0.94
df['vol_ewma'] = df['SnP500_return'].ewm(alpha=1 - lambda_).std()

threshold_high = df['vol_ewma'].quantile(0.5)
threshold_low  = df['vol_ewma'].quantile(0.5)

high_vol = df[df['vol_ewma'] >= threshold_high].copy()
low_vol  = df[df['vol_ewma'] <= threshold_low].copy()

model_high = smf.ols('USDKRW_return ~ SnP500_return', data=high_vol).fit()
model_low  = smf.ols('USDKRW_return ~ SnP500_return', data=low_vol).fit()

#%% 회귀계수 출력
print("고변동성 시기 회귀계수 (기울기):", model_high.params['SnP500_return'])
print("저변동성 시기 회귀계수 (기울기):", model_low.params['SnP500_return'])

#%% 시각화
plt.figure(figsize=(10, 6))

plt.scatter(high_vol['SnP500_return'], high_vol['USDKRW_return'],
            color='red', alpha=0.6, label='고변동성')
x_high = np.linspace(high_vol['SnP500_return'].min(), high_vol['SnP500_return'].max(), 100)
y_high = model_high.predict(pd.DataFrame({'SnP500_return': x_high}))
plt.plot(x_high, y_high, color='red', linewidth=2)

plt.scatter(low_vol['SnP500_return'], low_vol['USDKRW_return'],
            color='blue', alpha=0.6, label='저변동성')
x_low = np.linspace(low_vol['SnP500_return'].min(), low_vol['SnP500_return'].max(), 100)
y_low = model_low.predict(pd.DataFrame({'SnP500_return': x_low}))
plt.plot(x_low, y_low, color='blue', linewidth=2)

plt.xlabel("S&P500 Return")
plt.ylabel("USDKRW Return")
plt.title("EWMA 변동성 기준(S&P) 고/저 변동성 시기 USDKRW 회귀분석")
plt.legend()
plt.show()

#%% 
print(model_high.summary())
'''S&P 주식 시장이 불안정할 때 (변동성이 높을 때) 주가가 1%로 오르면 환율이 0.4496% 하락합니다.
p-value는 0.00로 1% 유의수준에서 유의하고, 모형 설명력은 45.9% 입니다.'''
#%%
print(model_low.summary())
'''S&P 주식 시장이 안정적일 때 (변동성이 낮을 때) 주가가 1%로 오르면 환율이 0.2715% 하락합니다.
p-value는 0.001로 1% 유의수준에서 통계적으로 유의하며, 모형 설명력은 12.7% 입니다.'''


# %%
