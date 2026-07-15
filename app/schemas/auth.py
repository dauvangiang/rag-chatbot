from pydantic import BaseModel


class LoginBase(BaseModel):
    password: str


class AdminLogin(LoginBase):
    email: str


class UserLogin(LoginBase):
    email: str


class OrgLogin(LoginBase):
    email: str
