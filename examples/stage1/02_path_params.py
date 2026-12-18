from enum import Enum
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

class ToolName(str, Enum):
    calc = "calc"
    search = "search"

@app.get("/sessions/me")
def my_session():
    return {"session": "mine"}

@app.get("/sessions/{session_id}")
def get_session(session_id: int):
    return {"session_id": session_id, "type": type(session_id).__name__}

@app.get("/tools/{tool}")
def get_tool(tool: ToolName):
    return {"tool": tool.value}

@app.get("/files/{file_path:path}")
def read_file(file_path: str):
    return {"file_path": file_path}

if __name__ == "__main__":
    c = TestClient(app)
    print(c.get("/sessions/me").json())
    print(c.get("/sessions/42").json())
    print("bad int:", c.get("/sessions/abc").status_code)
    print(c.get("/tools/calc").json(), "bad tool:", c.get("/tools/nope").status_code)
    print(c.get("/files/a/b/c.txt").json())
