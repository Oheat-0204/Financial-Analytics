#%%
import numpy as np
import pandas as pd
pd.options.display.float_format = '{:.4}'.format
import matplotlib.pyplot as plt
import seaborn as sns
import scipy.stats as stats
import statsmodels.api as sm
import statsmodels.formula.api as smf

#%%
import wooldridge as woo
woo.data('wage1', description=True)

#%%
wage1 = woo.dataWoo('wage1'); wage1

# %%
wage1.dtypes
wage1.describe().T

#%%
df_data=wage1[['wage','educ','exper','tenure']].copy()
df_data.describe().T

#%%
df_data[['lwage','leduc','lexper','ltenure']] = np.log(df_data[['wage','educ','exper','tenure']])
df_data

#%%
df_data.describe().T

#%%
df_data.replace(to_replace={'educ':0, 'tenure':0}, value=0.777, inplace=True)
df_data[['lwage','leduc','lexper','ltenure']] = np.log(df_data[['wage','educ','exper','tenure']])
df_data.describe().T

#%%
df_data.replace(to_replace={'educ':0.777, 'tenure':0.777}, value=0, inplace=True)
df_data.describe().min()

# %%
plt.figure(figsize=(20,4))
plt.subplot(1,4,1)
sns.histplot(data=df_data, x='wage', stat='density', kde=True, label='wage')
plt.legend()
plt.subplot(1,4,2)
sns.histplot(data=df_data, x='educ', stat='density', kde=True, label='educ')
plt.legend()
plt.subplot(1,4,3)
sns.histplot(data=df_data, x='exper', stat='density', kde=True, label='exper')
plt.legend()
plt.subplot(1,4,4)
sns.histplot(data=df_data, x='tenure', stat='density', kde=True, label='tenure')
plt.legend()
plt.show()

plt.figure(figsize=(20,4))
plt.subplot(1,4,1)
sns.histplot(data=df_data, x='lwage', stat='density', kde=True, label='lwage')
plt.legend()
plt.subplot(1,4,2)
sns.histplot(data=df_data, x='leduc', stat='density', kde=True, label='leduc')
plt.legend()
plt.subplot(1,4,3)
sns.histplot(data=df_data, x='lexper', stat='density', kde=True, label='lexper')
plt.legend()
plt.subplot(1,4,4)
sns.histplot(data=df_data, x='ltenure', stat='density', kde=True, label='ltenure')
plt.legend()
plt.show()

# %%
Table=pd.DataFrame({'mean':df_data.mean(),
                    'std':df_data.std(),
                    'skew':df_data.skew(),
                    'kurt':df_data.kurt()})
Table


# %%
