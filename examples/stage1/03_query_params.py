from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/sessions/{session_id}/messages")
def list_messages(session_id: int, limit: int = 10, keyword: str | None = None, verbose: bool = False):
    return {"session_id": session_id, "limit": limit, "keyword": keyword, "verbose": verbose}

@app.get("/search")
def search(q: str):
    return {"q": q}

if __name__ == "__main__":
    c = TestClient(app)
    print(c.get("/sessions/3/messages").json())
    print(c.get("/sessions/3/messages?limit=5&keyword=calc&verbose=1").json())
    print("bad limit:", c.get("/sessions/3/messages?limit=abc").status_code)
    print("missing q:", c.get("/search").status_code)
