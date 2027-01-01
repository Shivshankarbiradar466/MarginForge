import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, String, Integer, Float, DateTime, Text, ForeignKey, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
load_dotenv()
URL=os.getenv("DATABASE_URL", "postgresql+psycopg://marginforge:change_me@localhost:5432/marginforge")
if URL.startswith("sqlite"):
    engine=create_engine(URL, connect_args={"check_same_thread": False})
else:
    engine=create_engine(URL, pool_pre_ping=True, pool_size=5, max_overflow=10)
SessionLocal=sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
class Base(DeclarativeBase): pass
class User(Base):
    __tablename__="users"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    username:Mapped[str]=mapped_column(String(80),unique=True,index=True,nullable=False)
    email:Mapped[str]=mapped_column(String(254),unique=True,index=True,nullable=False)
    password_hash:Mapped[str]=mapped_column(String(255),nullable=False)
    role:Mapped[str]=mapped_column(String(20),default="admin",nullable=False)
    created_at:Mapped[object]=mapped_column(DateTime(timezone=True),server_default=func.now())
class Product(Base):
    __tablename__="products"
    sku:Mapped[str]=mapped_column(String(80),primary_key=True)
    name:Mapped[str]=mapped_column(String(160),nullable=False,index=True)
    category:Mapped[str]=mapped_column(String(80),default="General")
    cost:Mapped[float]=mapped_column(Float,default=0)
    current_price:Mapped[float]=mapped_column(Float,default=0)
    competitor_price:Mapped[float|None]=mapped_column(Float,nullable=True)
    stock:Mapped[int]=mapped_column(Integer,default=0)
    observed_units:Mapped[float]=mapped_column(Float,default=0)
    updated_at:Mapped[object]=mapped_column(DateTime(timezone=True),server_default=func.now(),onupdate=func.now())
class PriceEvent(Base):
    __tablename__="price_events"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    sku:Mapped[str]=mapped_column(String(80),index=True,nullable=False)
    old_price:Mapped[float]=mapped_column(Float,nullable=False)
    new_price:Mapped[float]=mapped_column(Float,nullable=False)
    reason:Mapped[str]=mapped_column(Text,nullable=False)
    created_at:Mapped[object]=mapped_column(DateTime(timezone=True),server_default=func.now())
class PasswordReset(Base):
    __tablename__="password_resets"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    user_id:Mapped[int]=mapped_column(Integer,ForeignKey("users.id",ondelete="CASCADE"),index=True,nullable=False)
    method:Mapped[str]=mapped_column(String(16),nullable=False)
    token_hash:Mapped[str]=mapped_column(String(64),index=True,nullable=False)
    expires_at:Mapped[object]=mapped_column(DateTime(timezone=True),nullable=False)
    attempts:Mapped[int]=mapped_column(Integer,default=0,nullable=False)
    used_at:Mapped[object|None]=mapped_column(DateTime(timezone=True),nullable=True)
    created_at:Mapped[object]=mapped_column(DateTime(timezone=True),server_default=func.now())
def get_db():
    db=SessionLocal()
    try: yield db
    finally: db.close()
def initialize(): Base.metadata.create_all(bind=engine)
