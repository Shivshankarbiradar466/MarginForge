import os, time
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
def ip(request:Request): return request.client.host if request.client else "unknown"
