import os, joblib, numpy as np
from datetime import datetime
from dotenv import load_dotenv
load_dotenv()
MODEL_PATH=os.getenv("MODEL_PATH","./artifacts/demand_model.joblib")
_cached=None
def get_model():
    global _cached
    if _cached is None and os.path.isfile(MODEL_PATH):
        try: _cached=joblib.load(MODEL_PATH)
        except Exception: _cached=None
    return _cached
def demand(product, price, multiplier=1.0, elasticity=-1.25):
    bundle=get_model(); base=max(float(product.current_price or 1),1.0)
    units=max(float(product.observed_units or 1),.1)
    if bundle:
        import pandas as pd
        row={"category":product.category or "General","sku_code":product.sku,"month":datetime.now().month,
             "weekday":datetime.now().weekday(),"unit_price":float(price),"is_promotion":0}
        try: units=max(float(bundle["model"].predict(pd.DataFrame([{k:row[k] for k in bundle["features"]}]))[0]),.05)
        except Exception: pass
    # Elasticity is a transparent scenario parameter, not causal proof.
    return max(0.0,units*(max(float(price),1)/base)**elasticity*multiplier)
def recommend(p,demand_multiplier=1,inventory=None,competitor=None,elasticity=-1.25):
    current=max(float(p.current_price),1); cost=max(float(p.cost),0)
    stock=max(int(p.stock if inventory is None else inventory),0)
    comp=competitor if competitor is not None else p.competitor_price
    comp=float(comp) if comp is not None and float(comp)>0 else None
    floor=max(cost*1.08,1); ceiling=max(current*1.25,floor)
    prices=np.linspace(max(floor,current*.75),ceiling,41)
    if comp is not None: prices=np.append(prices,np.clip(.7*current+.3*comp,floor,ceiling))
    best=None
    for price in np.unique(prices):
        units=demand(p,price,demand_multiplier,elasticity)
        if stock>0: units=min(units,stock)
        rev=price*units; profit=(price-cost)*units; score=rev+.15*max(profit,0)
        if best is None or score>best["score"]: best={"price":float(price),"units":units,"revenue":rev,"profit":profit,"score":score}
    observed=float(p.observed_units or 0)
    if stock<=max(2,int(observed*.15)):
        best["price"]=max(best["price"],current*1.03,floor); reason="Low inventory: protect margin and reduce stockout pressure."
    elif stock>=max(30,int(observed*3)):
        best["price"]=max(floor,min(best["price"],current*.98)); reason="High inventory: mild clearance scenario."
    else: reason="Balanced demand, competitor reference and margin optimization."
    price=round(max(best["price"],floor),2)
    final_units=demand(p,price,demand_multiplier,elasticity)
    if stock>0: final_units=min(final_units,stock)
    final_revenue=price*final_units
    final_profit=(price-cost)*final_units
    return {"sku":p.sku,"current_price":round(current,2),"recommended_price":price,
      "change_percent":round((price/current-1)*100,2),"estimated_units":round(final_units,2),
      "estimated_revenue":round(final_revenue,2),"estimated_profit":round(final_profit,2),
      "competitor_price":round(comp,2) if comp else None,"reason":reason,
      "model":"Random Forest model" if get_model() else "Fallback demand heuristic"}
