from typing import Annotated
from fastapi import Cookie, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

app = FastAPI()

class SessionCookies(BaseModel):
    session_id: str | None = Field(None, alias="session-id")
    theme: str = "light"
    lang: str = "zh"

@app.get("/me")
def me(cookies: Annotated[SessionCookies, Cookie()]):
    return cookies.model_dump()

if __name__ == "__main__":
    c = TestClient(app)
    print(c.get("/me").json())
    print(c.get("/me", cookies={"session-id": "abc", "theme": "dark", "tracker": "xyz"}).json())
