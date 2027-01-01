import os
from datetime import datetime, timedelta, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from dotenv import load_dotenv
load_dotenv()
from .database import initialize,get_db,SessionLocal,User,Product,PriceEvent,PasswordReset
from .security import hash_password,verify_password,make_token,read_token,limiter,register_limiter,forgot_limiter,reset_limiter,hash_reset_secret,verify_reset_secret,generate_otp,generate_reset_token,ip
from .schemas import RegisterIn,ForgotPasswordIn,ResetPasswordIn,ProductIn,PriceIn,PriceApplyIn
from .email_utils import send_reset_email,smtp_configured
from .pricing import recommend,get_model
security=HTTPBearer(auto_error=False)
@asynccontextmanager
async def lifespan(app):
    initialize()
    with SessionLocal() as db:
        uname=os.getenv("ADMIN_USERNAME","admin")
        if not db.scalar(select(User).where(User.username==uname)):
            db.add(User(username=uname,email=os.getenv("ADMIN_EMAIL","admin@marginforge.local"),
                password_hash=hash_password(os.getenv("ADMIN_PASSWORD","ChangeThisPassword-123!")),role="admin"))
        if db.scalar(select(func.count()).select_from(Product))==0:
            demo=[Product(sku="MF-1001",name="Wireless Headphones",category="Electronics",cost=850,current_price=1499,competitor_price=1450,stock=42,observed_units=20),
                  Product(sku="MF-1002",name="Smart Watch",category="Electronics",cost=1200,current_price=2199,competitor_price=2299,stock=15,observed_units=18),
                  Product(sku="MF-1003",name="Travel Backpack",category="Fashion",cost=500,current_price=999,competitor_price=899,stock=120,observed_units=12),
                  Product(sku="MF-1004",name="Coffee Maker",category="Home",cost=1800,current_price=2799,competitor_price=2699,stock=8,observed_units=10)]
            db.add_all(demo)
        db.commit()
    yield
app=FastAPI(title="MarginForge API",version="1.0.0",lifespan=lifespan)
origins=[x.strip() for x in os.getenv("CORS_ORIGINS","http://localhost:8501").split(",") if x.strip()]
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_credentials=True,allow_methods=["GET","POST","PUT"],allow_headers=["Authorization","Content-Type"])
@app.middleware("http")
async def headers(request,call_next):
    response=await call_next(request)
    response.headers["X-Content-Type-Options"]="nosniff"; response.headers["X-Frame-Options"]="DENY"
    response.headers["Referrer-Policy"]="strict-origin-when-cross-origin"
    if request.url.path.startswith("/auth"): response.headers["Cache-Control"]="no-store"
    return response
def current_user(creds:HTTPAuthorizationCredentials|None=Depends(security),db:Session=Depends(get_db)):
    if not creds: raise HTTPException(401,detail="Please sign in")
    username=read_token(creds.credentials); user=db.scalar(select(User).where(User.username==username))
    if not user: raise HTTPException(401,detail="Account not found")
    return user
@app.get("/health")
def health(): return {"status":"ok","app":"MarginForge"}
@app.post("/auth/register",status_code=201)
def register(request:Request,payload:RegisterIn,db:Session=Depends(get_db)):
    register_limiter.check(ip(request))
    if db.scalar(select(User).where(func.lower(User.username)==payload.username.lower())):
        raise HTTPException(409,detail="Username is already taken")
    if db.scalar(select(User).where(func.lower(User.email)==payload.email.lower())):
        raise HTTPException(409,detail="An account with that email already exists")
    user=User(username=payload.username,email=payload.email,password_hash=hash_password(payload.password),role="user")
    db.add(user); db.commit(); db.refresh(user)
    return {"access_token":make_token(user.username),"token_type":"bearer","username":user.username,"email":user.email,"role":user.role,"expires_in":3600}
@app.post("/auth/login")
def login(request:Request,username:str,password:str,db:Session=Depends(get_db)):
    limiter.check(ip(request)); user=db.scalar(select(User).where(User.username==username))
    if not user or not verify_password(password,user.password_hash): raise HTTPException(401,detail="Invalid username or password")
    return {"access_token":make_token(user.username),"token_type":"bearer","username":user.username,"role":user.role,"expires_in":3600}
@app.post("/auth/forgot-password")
def forgot_password(request:Request,payload:ForgotPasswordIn,db:Session=Depends(get_db)):
    forgot_limiter.check(ip(request))
    ident=payload.identifier.lower()
    user=db.scalar(select(User).where((func.lower(User.email)==ident)|(func.lower(User.username)==ident)))
    method=payload.method
    label="6-digit OTP" if method=="otp" else "password reset link"
    generic={"status":"ok","method":method,"delivery":"email","message":f"If an account matches that email or username, a {label} has been sent to the registered email."}
    if not user:
        return generic
    now=datetime.now(timezone.utc)
    # Invalidate any previous unused reset tokens for this user
    for existing in db.scalars(select(PasswordReset).where(PasswordReset.user_id==user.id,PasswordReset.used_at.is_(None))):
        existing.used_at=now
    if method=="otp":
        secret_value=generate_otp()
        ttl_minutes=15
        reset_link=None
    else:
        secret_value=generate_reset_token()
        ttl_minutes=30
        base_url=os.getenv("APP_BASE_URL","http://localhost:8501").rstrip("/")
        reset_link=f"{base_url}/?reset_token={secret_value}"
    db.add(PasswordReset(user_id=user.id,method=method,token_hash=hash_reset_secret(secret_value),expires_at=now+timedelta(minutes=ttl_minutes)))
    db.commit()
    dev_show=os.getenv("DEV_SHOW_RESET_CODE","true").lower() in ("1","true","yes")
    if smtp_configured():
        sent,err=send_reset_email(user.email,user.username,method,otp=secret_value if method=="otp" else None,reset_link=reset_link)
        if not sent:
            # Never silently pretend email succeeded if SMTP failed in dev; log error message safely
            if dev_show:
                generic["delivery"]="dev_preview"
                generic["email_error"]=err
                generic["dev_preview"]={"otp":secret_value} if method=="otp" else {"reset_link":reset_link,"token":secret_value}
        return generic
    if dev_show:
        generic["delivery"]="dev_preview"
        generic["dev_preview"]={"otp":secret_value} if method=="otp" else {"reset_link":reset_link,"token":secret_value}
    return generic
@app.post("/auth/reset-password")
def reset_password(request:Request,payload:ResetPasswordIn,db:Session=Depends(get_db)):
    reset_limiter.check(ip(request))
    now=datetime.now(timezone.utc)
    def as_utc(dt):
        return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt
    if payload.method=="otp":
        if not payload.identifier:
            raise HTTPException(422,detail="Please enter your registered email or username")
        ident=payload.identifier.lower()
        user=db.scalar(select(User).where((func.lower(User.email)==ident)|(func.lower(User.username)==ident)))
        if not user:
            raise HTTPException(400,detail="Invalid or expired OTP")
        rec=db.scalar(select(PasswordReset).where(PasswordReset.user_id==user.id,PasswordReset.method=="otp",PasswordReset.used_at.is_(None)).order_by(PasswordReset.id.desc()))
        if not rec or as_utc(rec.expires_at)<now:
            raise HTTPException(400,detail="Invalid or expired OTP")
        if rec.attempts>=5:
            rec.used_at=now; db.commit()
            raise HTTPException(429,detail="Too many invalid OTP attempts. Request a new OTP.")
        if not verify_reset_secret(payload.code_or_token,rec.token_hash):
            rec.attempts+=1
            if rec.attempts>=5: rec.used_at=now
            db.commit()
            raise HTTPException(400,detail="Invalid or expired OTP")
    else:
        token_hash=hash_reset_secret(payload.code_or_token)
        rec=db.scalar(select(PasswordReset).where(PasswordReset.method=="link",PasswordReset.token_hash==token_hash,PasswordReset.used_at.is_(None)).order_by(PasswordReset.id.desc()))
        if not rec or as_utc(rec.expires_at)<now:
            raise HTTPException(400,detail="Invalid or expired reset link")
        user=db.get(User,rec.user_id)
        if not user:
            raise HTTPException(400,detail="Invalid or expired reset link")
    user.password_hash=hash_password(payload.new_password)
    for open_rec in db.scalars(select(PasswordReset).where(PasswordReset.user_id==user.id,PasswordReset.used_at.is_(None))):
        open_rec.used_at=now
    db.commit()
    return {"status":"password_reset","message":"Your password has been updated. You can now sign in with your new password."}
@app.get("/auth/me")
def me(user:User=Depends(current_user)): return {"username":user.username,"role":user.role}
@app.get("/api/summary")
def summary(db:Session=Depends(get_db),user:User=Depends(current_user)):
    count=db.scalar(select(func.count()).select_from(Product)) or 0
    stock=db.scalar(select(func.coalesce(func.sum(Product.stock),0))) or 0
    avg=db.scalar(select(func.coalesce(func.avg(Product.current_price),0))) or 0
    events=db.scalar(select(func.count()).select_from(PriceEvent).where(func.date(PriceEvent.created_at)==func.current_date())) or 0
    return {"products":count,"stock":int(stock),"avg_price":round(float(avg),2),"price_updates_today":events,"model_loaded":bool(get_model())}
@app.get("/api/products")
def products(q:str="",limit:int=500,db:Session=Depends(get_db),user:User=Depends(current_user)):
    if len(q)>100 or not 1<=limit<=1000: raise HTTPException(422,detail="Invalid query or limit")
    stmt=select(Product).where((Product.sku.ilike(f"%{q}%"))|(Product.name.ilike(f"%{q}%"))).order_by(Product.name).limit(limit)
    return [product_dict(p) for p in db.scalars(stmt)]
def product_dict(p): return {"sku":p.sku,"name":p.name,"category":p.category,"cost":p.cost,"current_price":p.current_price,"competitor_price":p.competitor_price,"stock":p.stock,"observed_units":p.observed_units,"updated_at":str(p.updated_at)}
@app.post("/api/products")
def add_product(payload:ProductIn,db:Session=Depends(get_db),user:User=Depends(current_user)):
    sku=payload.sku.strip()
    if db.get(Product,sku): raise HTTPException(409,detail="SKU already exists")
    p=Product(sku=sku,name=payload.name.strip(),category=payload.category.strip() or "General",cost=payload.cost,current_price=payload.current_price,competitor_price=payload.competitor_price,stock=payload.stock,observed_units=0)
    db.add(p); db.commit(); return {"status":"created","sku":sku}
@app.post("/api/pricing/recommend")
def price(payload:PriceIn,db:Session=Depends(get_db),user:User=Depends(current_user)):
    p=db.get(Product,payload.sku)
    if not p: raise HTTPException(404,detail="SKU not found")
    return recommend(p,payload.demand_multiplier,payload.inventory_override,payload.competitor_price_override,payload.elasticity)
@app.post("/api/pricing/apply/{sku}")
def apply(sku:str,payload:PriceApplyIn|None=None,db:Session=Depends(get_db),user:User=Depends(current_user)):
    p=db.get(Product,sku)
    if not p: raise HTTPException(404,detail="SKU not found")
    if payload:
        result=recommend(p,payload.demand_multiplier,payload.inventory_override,payload.competitor_price_override,payload.elasticity)
    else:
        result=recommend(p)
    old=float(p.current_price); p.current_price=result["recommended_price"]
    db.add(PriceEvent(sku=sku,old_price=old,new_price=p.current_price,reason=result["reason"])); db.commit()
    return {"status":"applied","sku":sku,"new_price":p.current_price}
@app.get("/api/events")
def events(limit:int=100,db:Session=Depends(get_db),user:User=Depends(current_user)):
    if not 1<=limit<=500: raise HTTPException(422,detail="Limit must be 1-500")
    rows=db.scalars(select(PriceEvent).order_by(PriceEvent.id.desc()).limit(limit))
    return [{"id":e.id,"sku":e.sku,"old_price":e.old_price,"new_price":e.new_price,"reason":e.reason,"created_at":str(e.created_at)} for e in rows]
