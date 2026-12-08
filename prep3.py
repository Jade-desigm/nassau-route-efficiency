import pandas as pd, numpy as np
from prep import load, FACT
OFFSET={2021:904,2022:1269,2023:1269,2024:1635}   # fixed date shift per Order-ID year (found from Same Day orders)
ABBR={'Alabama':'AL','Arizona':'AZ','Arkansas':'AR','California':'CA','Colorado':'CO','Connecticut':'CT','Delaware':'DE','District of Columbia':'DC','Florida':'FL','Georgia':'GA','Idaho':'ID','Illinois':'IL','Indiana':'IN','Iowa':'IA','Kansas':'KS','Kentucky':'KY','Louisiana':'LA','Maine':'ME','Maryland':'MD','Massachusetts':'MA','Michigan':'MI','Minnesota':'MN','Mississippi':'MS','Missouri':'MO','Montana':'MT','Nebraska':'NE','Nevada':'NV','New Hampshire':'NH','New Jersey':'NJ','New Mexico':'NM','New York':'NY','North Carolina':'NC','North Dakota':'ND','Ohio':'OH','Oklahoma':'OK','Oregon':'OR','Pennsylvania':'PA','Rhode Island':'RI','South Carolina':'SC','South Dakota':'SD','Tennessee':'TN','Texas':'TX','Utah':'UT','Vermont':'VT','Virginia':'VA','Washington':'WA','West Virginia':'WV','Wisconsin':'WI','Wyoming':'WY'}
def build():
    df=load()
    for c in ['State/Province','City','Region','Ship Mode','Product Name']: df[c]=df[c].astype(str).str.strip()
    df['oid_year']=df['Order ID'].str.extract(r'^[A-Z]{2}-(\d{4})')[0].astype(int)
    df['lead_time']=df['gap']-df['oid_year'].map(OFFSET)
    n0=len(df); bad=df['lead_time']<0; df=df[~bad].copy()
    df['ship_date_est']=df['od']+pd.to_timedelta(df['lead_time'],unit='D')
    df['State_Code']=df['State/Province'].map(ABBR)
    return df,int(bad.sum())
if __name__=='__main__':
    df,bad=build(); print(len(df),bad); print(df['lead_time'].describe()); print(df.groupby('Ship Mode')['lead_time'].agg(['mean','std','min','max']).round(2))
    print((df['lead_time']>5).mean(), (df['lead_time']>=7).mean())
