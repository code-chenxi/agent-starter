from typing import Annotated
from fastapi import Cookie, FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/me")
def me(session_id: Annotated[str | None, Cookie()] = None, theme: Annotated[str, Cookie()] = "light"):
    return {"session_id": session_id, "theme": theme, "logged_in": session_id is not None}

if __name__ == "__main__":
    c = TestClient(app)
    print(c.get("/me").json())
    print(c.get("/me", cookies={"session_id": "abc123", "theme": "dark"}).json())
