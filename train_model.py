"""Train RandomForest demand model from Amazon Sale Report.csv.
Expected CSV columns: Date, Qty, Amount, Status, Category, SKU.
This predicts observed units, not a causally optimal price.
"""
import os,glob,re
import pandas as pd, numpy as np, joblib
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error,mean_squared_error
ROOT=os.path.dirname(os.path.abspath(__file__)); DATA=os.path.join(ROOT,"data"); ART=os.path.join(ROOT,"artifacts")
os.makedirs(ART,exist_ok=True)
def locate(name):
    for f in glob.glob(os.path.join(DATA,"**","*.csv"),recursive=True):
        if name.lower() in os.path.basename(f).lower(): return f
    return None
def numeric(s): return pd.to_numeric(s.astype(str).str.replace(r"[^0-9.\-]","",regex=True),errors="coerce")
def main():
    file=locate("Amazon Sale Report")
    if not file: raise SystemExit("Put Amazon Sale Report.csv inside data/ then run again.")
    df=pd.read_csv(file,low_memory=False); df.columns=[str(c).strip() for c in df.columns]
    required=["Date","Qty","Amount","Status","Category","SKU"]
    missing=[c for c in required if c not in df]
    if missing: raise SystemExit("Dataset missing columns: "+", ".join(missing))
    df["Qty"]=numeric(df.Qty); df["Amount"]=numeric(df.Amount); df["date"]=pd.to_datetime(df.Date,errors="coerce")
    df=df[(df.Qty>0)&(df.Amount>0)&df.date.notna()&(~df.Status.astype(str).str.contains("cancel",case=False,na=False))].copy()
    if len(df)<30: raise SystemExit("Not enough valid rows (need at least 30).")
    df["unit_price"]=(df.Amount/df.Qty.clip(lower=1)).clip(lower=1)
    df["month"]=df.date.dt.month; df["weekday"]=df.date.dt.weekday
    promo_col="promotion-ids" if "promotion-ids" in df else None
    df["is_promotion"]=df[promo_col].notna().astype(int) if promo_col else 0
    df["category"]=df.Category.fillna("General").astype(str).str.slice(0,60)
    df["sku_code"]=df.SKU.fillna("UNKNOWN").astype(str).str.slice(0,80)
    daily=df.groupby(["sku_code","category","date","month","weekday","is_promotion"],as_index=False).agg(unit_price=("unit_price","median"),units=("Qty","sum"))
    features=["category","sku_code","month","weekday","unit_price","is_promotion"]
    X,y=daily[features],daily.units.clip(lower=0); Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.2,random_state=42)
    prep=ColumnTransformer([("cat",OneHotEncoder(handle_unknown="ignore",min_frequency=2),["category","sku_code"]),("num","passthrough",["month","weekday","unit_price","is_promotion"])])
    model=Pipeline([("prep",prep),("rf",RandomForestRegressor(n_estimators=120,max_depth=16,min_samples_leaf=2,n_jobs=-1,random_state=42))])
    model.fit(Xtr,ytr); pred=np.maximum(model.predict(Xte),0)
    bundle={"model":model,"features":features,"metrics":{"mae_units":float(mean_absolute_error(yte,pred)),"rmse_units":float(mean_squared_error(yte,pred)**.5),"rows":int(len(daily))}}
    joblib.dump(bundle,os.path.join(ART,"demand_model.joblib"))
    # Build simple SKU catalogue from the provided sales data; cost is an explicit estimated proxy.
    products=df.groupby(["SKU","Category"],as_index=False).agg(current_price=("unit_price","median"),observed_units=("Qty","sum"))
    products["sku"]=products.SKU.astype(str); products["name"]=products.sku; products["category"]=products.Category.fillna("General")
    products["cost"]=(products.current_price*.55).round(2); products["competitor_price"]=np.nan; products["stock"]=0
    products=products[["sku","name","category","cost","current_price","competitor_price","stock","observed_units"]].drop_duplicates("sku").head(5000)
    products.to_csv(os.path.join(ART,"product_master.csv"),index=False)
    print("Training complete",bundle["metrics"]); print("Product catalogue saved:",len(products))
    print("Note: model predicts historical units. Cost/stock are estimated placeholders; update them in PostgreSQL.")
if __name__=="__main__": main()
