import pandas as pd, numpy as np
SRC='/mnt/user-data/uploads/Nassau_Candy_Distributor.csv'
CENT={'Alabama':(32.8,-86.8),'Alberta':(55.0,-115.0),'Arizona':(34.3,-111.7),'Arkansas':(34.9,-92.4),'British Columbia':(53.7,-127.6),'California':(37.2,-119.5),'Colorado':(39.0,-105.5),'Connecticut':(41.6,-72.7),'Delaware':(39.0,-75.5),'District of Columbia':(38.9,-77.0),'Florida':(28.6,-82.4),'Georgia':(32.7,-83.4),'Idaho':(44.4,-114.6),'Illinois':(40.0,-89.2),'Indiana':(39.9,-86.3),'Iowa':(42.1,-93.5),'Kansas':(38.5,-98.4),'Kentucky':(37.5,-85.3),'Louisiana':(31.1,-92.0),'Maine':(45.4,-69.2),'Manitoba':(55.0,-97.0),'Maryland':(39.0,-76.8),'Massachusetts':(42.3,-71.8),'Michigan':(44.3,-85.4),'Minnesota':(46.3,-94.3),'Mississippi':(32.7,-89.7),'Missouri':(38.4,-92.5),'Montana':(47.0,-109.6),'Nebraska':(41.5,-99.8),'Nevada':(39.3,-116.6),'New Brunswick':(46.5,-66.2),'New Hampshire':(43.7,-71.6),'New Jersey':(40.1,-74.7),'New Mexico':(34.4,-106.1),'New York':(42.9,-75.5),'Newfoundland and Labrador':(53.1,-57.7),'North Carolina':(35.6,-79.4),'North Dakota':(47.5,-100.5),'Nova Scotia':(45.0,-63.0),'Ohio':(40.3,-82.8),'Oklahoma':(35.6,-97.5),'Ontario':(50.0,-85.0),'Oregon':(43.9,-120.6),'Pennsylvania':(40.9,-77.8),'Prince Edward Island':(46.4,-63.2),'Quebec':(52.0,-71.8),'Rhode Island':(41.7,-71.5),'Saskatchewan':(54.0,-106.0),'South Carolina':(33.9,-80.9),'South Dakota':(44.4,-100.2),'Tennessee':(35.9,-86.4),'Texas':(31.5,-99.3),'Utah':(39.3,-111.7),'Vermont':(44.0,-72.7),'Virginia':(37.5,-78.8),'Washington':(47.4,-120.5),'West Virginia':(38.6,-80.6),'Wisconsin':(44.6,-89.9),'Wyoming':(43.0,-107.5)}
FACT={"Lot's O' Nuts":(32.881893,-111.768036),"Wicked Choccy's":(32.076176,-81.088371),'Sugar Shack':(48.11914,-96.18115),'Secret Factory':(41.446333,-90.565487),'The Other Factory':(35.1175,-89.971107)}
P2F={'Wonka Bar - Nutty Crunch Surprise':"Lot's O' Nuts",'Wonka Bar - Fudge Mallows':"Lot's O' Nuts",'Wonka Bar -Scrumdiddlyumptious':"Lot's O' Nuts",
'Wonka Bar - Milk Chocolate':"Wicked Choccy's",'Wonka Bar - Triple Dazzle Caramel':"Wicked Choccy's",
'Laffy Taffy':'Sugar Shack','SweeTARTS':'Sugar Shack','Nerds':'Sugar Shack','Fun Dip':'Sugar Shack','Fizzy Lifting Drinks':'Sugar Shack',
'Everlasting Gobstopper':'Secret Factory','Lickable Wallpaper':'Secret Factory','Wonka Gum':'Secret Factory',
'Hair Toffee':'The Other Factory','Kazookles':'The Other Factory'}
def hav(a,b,c,d):
    a,b,c,d=map(np.radians,(a,b,c,d)); h=np.sin((c-a)/2)**2+np.cos(a)*np.cos(c)*np.sin((d-b)/2)**2
    return 3958.8*2*np.arcsin(np.sqrt(h))
def load():
    df=pd.read_csv(SRC)
    df['od']=pd.to_datetime(df['Order Date'],format='%d-%m-%Y'); df['sd']=pd.to_datetime(df['Ship Date'],format='%d-%m-%Y')
    df['gap']=(df['sd']-df['od']).dt.days; df['yr']=df['od'].dt.year
    df['rel_lt']=df['gap']-df.groupby('yr')['gap'].transform('mean')
    df['Factory']=df['Product Name'].map(P2F)
    df['clat']=df['State/Province'].map(lambda s:CENT[s][0]); df['clon']=df['State/Province'].map(lambda s:CENT[s][1])
    for f,(la,lo) in FACT.items(): df['dist_'+f]=hav(la,lo,df['clat'],df['clon'])
    df['distance']=[r['dist_'+r['Factory']] for _,r in df.iterrows()]
    df['Profit Margin %']=df['Gross Profit']/df['Sales']*100
    return df
if __name__=='__main__':
    df=load(); print(df['Factory'].value_counts()); print(df[['rel_lt','distance','gap']].corr().round(3))
    print(df.groupby('Ship Mode')['distance'].mean().round(0)); print(df['rel_lt'].describe())
