# 06 Deployment

Index: [Learning index](../../README.en.md) (check items off in the workbench / mind map). Companion: `react-lab/06-deploy/`. Project anchors: `Dockerfile`, `compose.yaml` (the backend binds only `127.0.0.1:8000`), and `AGENT_CORS_ORIGINS` / `AGENT_API_TOKEN` in `app/core/config.py`.

## Goals

- Produce static files with `npm run build` and understand how they differ from the dev server;
- Choose the right deployment topology: same-origin reverse proxy first, and a correctly configured CORS allowlist when cross-origin;
- After deployment, streaming is not buffered, the Token is not in the frontend bundle, and refreshes do not 404.

## Essential concepts

### Build output is plain static files

`npm run build` compiles and bundles the TSX into `dist/` (`index.html` plus hashed JS/CSS); no Node runtime is needed anymore, and any static server can host it. Use `npm run preview` to preview the output locally before going live. Note that the build-time variable `VITE_API_BASE` is baked in **at bundle time**; changing environments means rebuilding, and changing server environment variables at runtime has no effect on an already-bundled frontend.

### Three topologies; prefer same-origin

1. **Same-origin reverse proxy (recommended)**: under one domain, `/` serves the static files and `/api/` forwards to backend port 8000 (stripping the prefix, just like the Vite proxy in development). The browser stays same-origin throughout, so no CORS; the backend keeps binding only loopback or the internal network and is never exposed directly.
2. **Cross-origin direct connection**: the frontend lives at `https://app.example.com` and the API on another domain; build the frontend with `VITE_API_BASE=https://api.example.com` and set the backend's `AGENT_CORS_ORIGINS=https://app.example.com` (exact Origins, comma-separated, at most 32; `*` is rejected — see `app/core/cors.py`). This project's CORS-allowed methods and headers exactly cover what the frontend needs (`Authorization`, `Content-Type`, `X-Request-ID`).
3. **Backend also hosting the static files**: FastAPI can mount `StaticFiles`, but that means changing backend code and is out of scope for this stage; sharing a process with the API routes also invites path conflicts. Default to option 1.

This project's `compose.yaml` binds the backend only to `127.0.0.1:8000`, signalling its role as a "local/internal service with a proxy in front". When the frontend and proxy go on the same machine, the proxy forwards `/api/` to `127.0.0.1:8000`; do not change the backend port to be open to the public internet.

### Two switches for streaming deployment

SSE through a reverse proxy requires response buffering to be off, or frames are held until complete before being sent down and streaming becomes one big chunk (the backend already sends `Cache-Control: no-cache` and `X-Accel-Buffering: no`, but the proxy side must still cooperate, e.g. Nginx `proxy_buffering off;` with a longer `proxy_read_timeout`). Static hosting also needs an SPA fallback: unknown paths return `index.html`, or refreshing a sub-route 404s — but the `/api/` prefix must not be swallowed by the fallback.

### Where the Token belongs

`AGENT_API_TOKEN` is a shared secret: once it is in the frontend bundle it is public, and anyone opening the JS can use it to call your API. The deployment shape decides where it goes:

- Personal use with a same-origin proxy: the proxy injects the `Authorization` header when forwarding `/api/`, and the browser never sees the Token; the proxy itself guards the door with its own access control (internal network, Basic Auth, VPN).
- Multi-user use: a single Token was never a multi-user identity system (`app/core/auth.py` says so explicitly). Either keep it off the public internet, or first build a real login system (the JWT task in Stage 2) and have the frontend store only each user's own credentials.
- Local development: no Token by default, and the zero-config flow is unchanged.

## Hands-on task

Build lesson 05's UI and run it same-origin (simulating production locally):

1. Build: `npm run build` and confirm `dist/` is produced; open `npm run preview` and check the page loads (the `/api` proxy is not in preview, so API failures are expected here — fixed in the next step).
2. Same-origin hosting: use a static server plus reverse proxy to serve both `dist/` and `/api/` → `127.0.0.1:8000` (the example uses an Nginx config snippet, below; locally any equivalent tool verifies the idea). Keep the backend running via `.venv/bin/python -m uvicorn app:app` or Compose.
3. Verify the full chain: open the hosted address and confirm the conversation list, streaming send, tool cards, and approval confirmation all work; when sending `calc 12*8+5`, the answer appears piece by piece (proving the proxy is not buffering).
4. Cross-origin comparison (optional): host the frontend separately on another port, build with `VITE_API_BASE` pointing straight at the backend, reproduce the CORS error without an allowlist, then set the backend's `AGENT_CORS_ORIGINS` to the frontend's exact Origin, restart, and verify it recovers.
5. Security self-check: search the `dist/` output for the `AGENT_API_TOKEN` value and the model Key and confirm neither exists; confirm backend port 8000 is not open to the public internet (loopback/internal binding only).

## Code examples

Same-origin reverse proxy (Nginx snippet: `/api/` forwarded with prefix stripped, buffering off to preserve streaming, SPA fallback that does not swallow the API):

```nginx
server {
    listen 80;
    root /srv/agent-web/dist;

    location /api/ {
        proxy_pass http://127.0.0.1:8000/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_buffering off;          # SSE frames sent down one by one, not batched
        proxy_read_timeout 300s;      # long turns are not cut off by the proxy
        # For personal use, the proxy injects it; the browser never sees the Token:
        # proxy_set_header Authorization "Bearer <value of AGENT_API_TOKEN>";
    }

    location / {
        try_files $uri $uri/ /index.html;  # SPA fallback
    }
}
```

Build and backend config for the cross-origin approach (for the comparison experiment):

```bash
# Frontend: the base address is baked in at bundle time; rebuild to change environments
VITE_API_BASE=https://api.example.com npm run build

# Backend: exact-Origin allowlist; wildcards are rejected
AGENT_CORS_ORIGINS=https://app.example.com .venv/bin/python -m uvicorn app:app
```

## Official docs

- Vite: [Production Build](https://vite.dev/guide/build), [Static Deploy](https://vite.dev/guide/static-deploy), [Env Variables and Modes](https://vite.dev/guide/env-and-mode)
- React (Chinese): [Building a React App from Scratch](https://zh-hans.react.dev/learn/build-a-react-app-from-scratch)
- MDN: [CORS](https://developer.mozilla.org/zh-CN/docs/Web/HTTP/CORS)

## Acceptance criteria

- [ ] The `dist/` build output, opened via same-origin hosting, supports the full chain: conversations, streaming, tool cards, approvals;
- [ ] Streaming answers appear piece by piece rather than arriving as one chunk (proxy buffering is off);
- [ ] Refreshing any frontend path does not 404, and `/api/` requests are not swallowed by the SPA fallback;
- [ ] No Token/model Key can be found in the output, and the backend port is not directly exposed to the public internet;
- [ ] You can explain what each topology — same-origin proxy and cross-origin allowlist — needs configured, and where the Token goes in each.

## Common pitfalls

- **API calls all failing in preview and assuming the build is broken**: `vite preview` does not include the dev proxy by default; production relies on a reverse proxy or `VITE_API_BASE`. Sort out which environment you are in first.
- **Changing server environment variables and expecting the frontend to pick it up**: `VITE_` variables are baked in at bundle time; changing the API address requires a rebuild.
- **Proxy buffering eating the stream**: if the UI goes from piece-by-piece to one chunk, check `proxy_buffering` and timeouts before suspecting the backend.
- **SPA fallback swallowing the API**: `try_files` falling back `/api/...` to `index.html` makes the API return HTML and JSON parsing fail; the API prefix needs its own `location`.
- **Taking shortcuts by bundling the Token into the frontend or opening the backend port to the public internet**: both hand over the shared secret/service directly; same-origin proxy injection plus loopback binding is this project's intended shape.
