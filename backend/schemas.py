from pydantic import BaseModel, Field, ConfigDict, field_validator
import re
class RegisterIn(BaseModel):
    model_config=ConfigDict(extra="forbid")
    username:str=Field(min_length=3,max_length=80)
    email:str=Field(min_length=5,max_length=254)
    password:str=Field(min_length=8,max_length=128)
    @field_validator("username")
    @classmethod
    def valid_username(cls,v:str)->str:
        v=v.strip()
        if not re.fullmatch(r"[A-Za-z0-9._-]+",v):
            raise ValueError("Username may only contain letters, numbers, dots, underscores, and hyphens")
        return v
    @field_validator("email")
    @classmethod
    def valid_email(cls,v:str)->str:
        v=v.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",v):
            raise ValueError("Please enter a valid email address")
        return v
from typing import Literal
from urllib.parse import urlparse, parse_qs
class ForgotPasswordIn(BaseModel):
    model_config=ConfigDict(extra="forbid")
    identifier:str=Field(min_length=3,max_length=254)
    method:Literal["otp","link"]="otp"
    @field_validator("identifier")
    @classmethod
    def clean_identifier(cls,v:str)->str:
        return v.strip()
class ResetPasswordIn(BaseModel):
    model_config=ConfigDict(extra="forbid")
    method:Literal["otp","link"]="otp"
    identifier:str|None=Field(default=None,max_length=254)
    code_or_token:str=Field(min_length=4,max_length=512)
    new_password:str=Field(min_length=8,max_length=128)
    @field_validator("identifier")
    @classmethod
    def clean_opt_identifier(cls,v:str|None)->str|None:
        return v.strip() if v else None
    @field_validator("code_or_token")
    @classmethod
    def clean_code_or_token(cls,v:str)->str:
        raw=v.strip()
        # Allow users to paste the full reset link URL directly
        if "reset_token=" in raw:
            parsed=parse_qs(urlparse(raw).query)
            if parsed.get("reset_token"):
                return parsed["reset_token"][0].strip()
        return raw
class ProductIn(BaseModel):
    model_config=ConfigDict(extra="forbid")
    sku:str=Field(min_length=1,max_length=80)
    name:str=Field(min_length=1,max_length=160)
    category:str=Field(default="General",max_length=80)
    cost:float=Field(ge=0,le=10000000)
    current_price:float=Field(gt=0,le=10000000)
    competitor_price:float|None=Field(default=None,gt=0,le=10000000)
    stock:int=Field(default=0,ge=0,le=10000000)
class PriceIn(BaseModel):
    model_config=ConfigDict(extra="forbid")
    sku:str=Field(min_length=1,max_length=80)
    demand_multiplier:float=Field(default=1,ge=.2,le=5)
    inventory_override:int|None=Field(default=None,ge=0,le=10000000)
    competitor_price_override:float|None=Field(default=None,gt=0,le=10000000)
    elasticity:float=Field(default=-1.25,ge=-4,le=-.1)
class PriceApplyIn(BaseModel):
    model_config=ConfigDict(extra="forbid")
    demand_multiplier:float=Field(default=1,ge=.2,le=5)
    inventory_override:int|None=Field(default=None,ge=0,le=10000000)
    competitor_price_override:float|None=Field(default=None,gt=0,le=10000000)
    elasticity:float=Field(default=-1.25,ge=-4,le=-.1)
