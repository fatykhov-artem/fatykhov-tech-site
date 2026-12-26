from pydantic import BaseModel


class AuthRequestBody(BaseModel):
    resend: bool = False


class VerifyRequestBody(BaseModel):
    code: str
