import os, time, hashlib, hmac, secrets
from collections import defaultdict, deque
from threading import Lock
import jwt
from dotenv import load_dotenv
from pwdlib import PasswordHash
from fastapi import HTTPException, Request
load_dotenv()
password_hash=PasswordHash.recommended()
SECRET=os.getenv("SECRET_KEY", "unsafe-dev-secret-change-in-production")
def hash_password(p): return password_hash.hash(p)
def verify_password(p,h):
    try: return password_hash.verify(p,h)
    except Exception: return False
def make_token(username):
    now=int(time.time())
    return jwt.encode({"sub":username,"iat":now,"exp":now+3600},SECRET,algorithm="HS256")
def read_token(token):
    try:
        d=jwt.decode(token,SECRET,algorithms=["HS256"])
        if not d.get("sub"): raise ValueError()
        return d["sub"]
    except Exception: raise HTTPException(401,detail="Session expired or invalid")
class Limiter:
    def __init__(self): self.items=defaultdict(deque); self.lock=Lock()
    def check(self,key):
        now=time.time()
        with self.lock:
            q=self.items[key]
            while q and now-q[0]>300: q.popleft()
            if len(q)>=8: raise HTTPException(429,detail="Too many login attempts. Wait five minutes.")
            q.append(now)
limiter=Limiter()
register_limiter=Limiter()
forgot_limiter=Limiter()
reset_limiter=Limiter()
def hash_reset_secret(value:str)->str:
    return hashlib.sha256(f"{SECRET}:{value}".encode("utf-8")).hexdigest()
def verify_reset_secret(value:str,expected_hash:str)->bool:
    return hmac.compare_digest(hash_reset_secret(value),expected_hash)
def generate_otp()->str:
    return f"{secrets.randbelow(1_000_000):06d}"
def generate_reset_token()->str:
    return secrets.token_urlsafe(32)
def ip(request:Request): return request.client.host if request.client else "unknown"
