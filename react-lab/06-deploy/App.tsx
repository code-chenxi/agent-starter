// 阶段 4 · 06 部署：构建后自检页。
// 显示打包时写死的 API 基地址，并探活后端，验证同源代理/跨源配置。
// 运行方式见同目录 README.md（复制为 Vite 项目的 src/App.tsx 后 build）。
import { useEffect, useState } from "react";

// VITE_API_BASE 在 npm run build 时写死进产物，运行时改环境变量无效；
// 未设置时默认 /api（同源反向代理，见文档 06 节）。
const API_BASE: string = import.meta.env.VITE_API_BASE ?? "/api";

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
    fetch(`${API_BASE}/health`)
      .then(async (res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        // 若 SPA 回退把 /api/ 吞掉，这里拿到的是 index.html，
        // res.json() 会抛错——正是要暴露的部署问题。
        setHealth((await res.json()) as Health);
      })
      .catch((e: unknown) =>
        setError(e instanceof Error ? e.message : String(e)),
      );
  }, []);

  return (
    <main style={{ fontFamily: "system-ui", padding: 24 }}>
      <h1>部署自检</h1>
      <p>
        API 基地址：<code>{API_BASE}</code>
        （构建模式 {import.meta.env.MODE}）
      </p>
      {error && (
        <p role="alert" style={{ color: "crimson" }}>
          探活失败：{error}。同源部署查反向代理 /api/ 转发与 SPA
          回退是否吞了 API；跨源部署查后端 AGENT_CORS_ORIGINS 是否为本页精确
          Origin。
        </p>
      )}
      {health && (
        <>
          <p>
            后端状态 {health.status} · 模式 {health.mode} · 编排{" "}
            {health.orchestrator}
          </p>
          <ul>
            {health.tools.map((t) => (
              <li key={t}>{t}</li>
            ))}
          </ul>
          <p>
            探活通过后，再按文档 06 节验收：流式逐段出现（代理关缓冲）、
            刷新不 404、产物里搜不到 Token。
          </p>
        </>
      )}
      {!health && !error && <p>正在探活…</p>}
    </main>
  );
}
