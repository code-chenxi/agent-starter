# 45-background-tasks：响应后写通知文件（临时目录）
import tempfile
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI
from fastapi.testclient import TestClient

app = FastAPI()
tmpdir = Path(tempfile.mkdtemp())
log_file = tmpdir / "notifications.log"
order: list[str] = []


def write_notification(email: str, message: str) -> None:
    order.append("notify")
    with log_file.open("a", encoding="utf-8") as f:
        f.write(f"{email}: {message}\n")


def write_audit(action: str) -> None:
    order.append("audit")


@app.post("/notify/{email}")
async def notify(email: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(write_notification, email, "任务完成")
    background_tasks.add_task(write_audit, "notify")
    return {"message": "已受理，通知随后发送"}


if __name__ == "__main__":
    client = TestClient(app)
    r = client.post("/notify/chenxi@example.com")
    assert r.json()["message"].startswith("已受理")
    # TestClient 会等后台任务执行完再返回，故可直接断言
    assert "chenxi@example.com: 任务完成" in log_file.read_text(encoding="utf-8")
    assert order == ["notify", "audit"]
    print("45 OK：响应先返回，后台任务按序执行并落盘")
