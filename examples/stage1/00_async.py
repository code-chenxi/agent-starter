import asyncio, time
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

async def fake_llm(name: str, delay: float) -> str:
    await asyncio.sleep(delay)
    return f"{name} done"

@app.get("/parallel")
async def parallel():
    t0 = time.perf_counter()
    a, b = await asyncio.gather(fake_llm("A", 0.3), fake_llm("B", 0.1))
    return {"results": [a, b], "elapsed": round(time.perf_counter() - t0, 2)}

@app.get("/sync")
def sync_route():
    time.sleep(0.05)  # 普通 def 进线程池，阻塞也无妨
    return {"mode": "sync"}

if __name__ == "__main__":
    c = TestClient(app)
    print(c.get("/parallel").json())  # elapsed 约 0.3 而非 0.4，证明并发
    print(c.get("/sync").json())
