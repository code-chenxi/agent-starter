# 运行：python python-lab/13-whatnow/main.py
"""阶段 0 Python 学习 · 13：接下来？（官方教程第 13 章）。

配套文档：docs/learning/stages/stage0/13-whatnow.md
把本章推荐的文档与资源入口整理成字典，校验链接格式后打印，
方便学完教程后按需查阅：内置对象、标准库、安装模块、语言参考、FAQ。
"""

from urllib.parse import urlparse

# 本章推荐入口：名称 -> 官方链接（与文档正文一致）
RESOURCES = {
    "Python 内置对象参考": "https://docs.python.org/zh-cn/3.15/builtins/index.html#builtins-index",
    "Python 标准库": "https://docs.python.org/zh-cn/3.15/library/index.html",
    "安装 Python 模块": "https://docs.python.org/zh-cn/3.15/installing/index.html#installing-index",
    "Python 语言参考手册": "https://docs.python.org/zh-cn/3.15/reference/index.html",
    "常见问题 FAQ": "https://docs.python.org/zh-cn/3.15/faq/index.html#faq-index",
    "Python 主网站": "https://www.python.org/",
    "Python 文档": "https://docs.python.org",
    "PyPI": "https://pypi.org/",
    "Python Cookbook": "https://code.activestate.com/recipes/langs/python/",
    "PyVideo": "https://pyvideo.org/",
    "SciPy": "https://scipy.org/",
    "邮件列表档案": "https://mail.python.org/pipermail/",
}

# 校验：每条都是 https 链接且带域名；提问入口邮箱格式正确
for name, url in RESOURCES.items():
    parsed = urlparse(url)
    assert parsed.scheme == "https", (name, url)
    assert parsed.netloc, (name, url)
assert len(RESOURCES) == 12
assert "python-list@python.org".count("@") == 1

print("学完教程后，查资料去这些地方：")
for name, url in RESOURCES.items():
    print(f"- {name}: {url}")
print("提问前先查 FAQ；问题可发到 comp.lang.python 或 python-list@python.org")
print("断言全部通过")
