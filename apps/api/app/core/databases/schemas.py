from pydantic import BaseModel, ConfigDict

class UserLogin(BaseModel):
    username: str
    password: str

class USerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int