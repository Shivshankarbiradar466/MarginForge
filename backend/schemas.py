from pydantic import BaseModel, Field, ConfigDict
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
