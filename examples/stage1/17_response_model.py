from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()

class UserIn(BaseModel):
    name: str
    password: str

class UserOut(BaseModel):
    name: str
    role: str = "user"

@app.post("/users")
def create_user(user: UserIn) -> UserOut:
    return {"name": user.name, "password": user.password, "internal_note": "secret"}

@app.get("/users")
def list_users() -> list[UserOut]:
    return [{"name": "a", "password": "x"}, {"name": "b", "role": "admin"}]

if __name__ == "__main__":
    c = TestClient(app)
    print(c.post("/users", json={"name": "chenxi", "password": "p@ss"}).json())
    print(c.get("/users").json())
