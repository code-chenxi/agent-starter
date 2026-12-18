"""阶段2 19：模板引擎（jinja2 临时目录）。"""
import tempfile
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.testclient import TestClient

tmp = Path(tempfile.mkdtemp())
(tmp / "base.html").write_text(
    "<html><body>{% block content %}{% endblock %}</body></html>", encoding="utf-8")
(tmp / "item.html").write_text(
    "{% extends 'base.html' %}{% block content %}"
    "<h1>{{ name }}</h1><ul>{% for t in tags %}<li>{{ t }}</li>{% endfor %}</ul>"
    "{% endblock %}", encoding="utf-8")

templates = Jinja2Templates(directory=str(tmp))
app = FastAPI()

@app.get("/items/{item_id}", response_class=HTMLResponse)
def page(request: Request, item_id: int):
    return templates.TemplateResponse(
        request, "item.html",
        {"name": f"<b>item-{item_id}</b>", "tags": ["a", "b"]})

if __name__ == "__main__":
    c = TestClient(app)
    r = c.get("/items/3")
    assert r.status_code == 200
    assert "&lt;b&gt;item-3" in r.text      # 自动转义防 XSS
    assert "<li>a</li>" in r.text and "<li>b</li>" in r.text
    print("19-templates OK")
