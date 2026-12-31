# 运行：python ai-lab/deploy/03-https/main.py
"""部署 03-https：本地模拟生成 HTTPS 反向代理配置，不申请真证书。"""

DOMAIN = "api.example.com"
BACKEND = "127.0.0.1:8000"


def caddy_config(domain: str, backend: str) -> str:
    return f"""{domain} {{
    reverse_proxy {backend}
}}
# Caddy 会自动申请/续期 Let's Encrypt 证书并做 HTTP->HTTPS 跳转"""


def nginx_config(domain: str, backend: str) -> str:
    return f"""server {{
    listen 443 ssl;
    server_name {domain};
    ssl_certificate     /etc/letsencrypt/live/{domain}/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/{domain}/privkey.pem;
    location / {{
        proxy_pass http://{backend};
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }}
}}"""


def main() -> None:
    print("== Caddy 配置（模拟）==")
    print(caddy_config(DOMAIN, BACKEND))
    print("\n== Nginx 配置（模拟）==")
    print(nginx_config(DOMAIN, BACKEND))
    print("\nUvicorn 侧需加 --proxy-headers 才会采信 X-Forwarded-* 头")

    assert "reverse_proxy" in caddy_config(DOMAIN, BACKEND)
    assert "X-Forwarded-Proto" in nginx_config(DOMAIN, BACKEND)
    assert "privkey" in nginx_config(DOMAIN, BACKEND)
    print("断言通过：两份配置都包含关键项（未真连、未申请证书）")


if __name__ == "__main__":
    main()
