"""Load artifacts/product_master.csv into PostgreSQL. Existing SKUs are skipped."""
import os,pandas as pd
from dotenv import load_dotenv
from sqlalchemy import select
from backend.database import initialize,SessionLocal,Product
load_dotenv(); initialize()
path="./artifacts/product_master.csv"
if not os.path.isfile(path): raise SystemExit("Missing artifacts/product_master.csv. Run python train_model.py first.")
df=pd.read_csv(path).dropna(subset=["sku","current_price"]).fillna({"category":"General","cost":0,"stock":0,"observed_units":0})
with SessionLocal() as db:
    added=0
    for _,r in df.iterrows():
        sku=str(r.sku).strip()
        if not sku or db.get(Product,sku): continue
        db.add(Product(sku=sku,name=str(r["name"] if "name" in r else sku),category=str(r.category),cost=float(r.cost),current_price=max(float(r.current_price),.01),competitor_price=None if pd.isna(r.competitor_price) else float(r.competitor_price),stock=max(int(r.stock),0),observed_units=max(float(r.observed_units),0)))
        added+=1
    db.commit()
print(f"Imported {added} products.")
