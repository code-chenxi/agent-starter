// 阶段 4 · 01 环境与 Vite：探活本项目后端 GET /health。
// 运行方式见同目录 README.md（复制为 Vite 项目的 src/App.tsx）。
import { useEffect, useState } from "react";

interface Health {
  status: string;
  mode: string;
  orchestrator: string;
  tools: string[];
}

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // /api 前缀由 vite.config.ts 的 server.proxy 转发到
    // http://127.0.0.1:8000 并去掉前缀，浏览器全程同源。
    fetch("/api/health")
      .then(async (res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        setHealth((await res.json()) as Health);
      })
      .catch((e: unknown) =>
        setError(e instanceof Error ? e.message : String(e)),
      );
  }, []);

  if (error) {
    return (
      <main style={{ fontFamily: "system-ui", padding: 24 }}>
        <h1>Agent 前端</h1>
        <p>连不上后端：{error}</p>
        <p>
          先在仓库根启动后端（
          <code>.venv/bin/python -m uvicorn app:app --reload</code>
          ），确认 vite.config.ts 已配 /api 代理，再刷新本页。
        </p>
      </main>
    );
  }
  if (!health) {
    return (
      <main style={{ fontFamily: "system-ui", padding: 24 }}>
        <p>正在探活…</p>
      </main>
    );
  }
  return (
    <main style={{ fontFamily: "system-ui", padding: 24 }}>
      <h1>Agent 前端</h1>
      <p>
        状态 {health.status} · 模式 {health.mode} · 编排 {health.orchestrator}
      </p>
      <h2>已注册工具</h2>
      <ul>
        {health.tools.map((t) => (
          <li key={t}>{t}</li>
        ))}
      </ul>
    </main>
  );
}
