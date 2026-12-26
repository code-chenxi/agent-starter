"""Auto annotation diagrams for multiline Python code blocks.

Judgement call (2026-12-26, user: 所有多行代码块下面都增加标注图和
图例，你可以自己判断有没有必要加): a diagram is generated only
when it teaches something -- multiline Python with at least two
recognisable constructs and at least one core construct (route,
model class, dependency, parameter marker, ...).  Terminal output,
JSON responses, directory trees, pure import lists and one-line
fragments get no diagram: the block itself already says it all.

The diagram excerpts the key lines only (never a full duplicate of
a long block), boxes the exact fragment in a dashed border, and
the legend explains each fragment from what is actually in the
code (path, method, parameter names, constraints, status code).
The blog mirrors this module in src/code-annot.js; keep the two
in sync.
"""

from __future__ import annotations

import html
import re

_COLORS = ["#3b82f6", "#22c55e", "#f97316", "#a855f7", "#ec4899"]
_RGBA = [
    "rgba(59,130,246,.16)", "rgba(34,197,94,.16)",
    "rgba(249,115,22,.16)", "rgba(168,85,247,.16)",
    "rgba(236,72,153,.16)",
]

_MODULE_NOTES = {
    "fastapi": "FastAPI 框架本身：应用、路由、参数声明都从这里来",
    "pydantic": "Pydantic 数据校验：模型字段的类型与约束靠它检查",
    "typing": "类型标注工具，告诉 FastAPI 参数应该是什么类型",
    "typing_extensions": "类型标注工具，告诉 FastAPI 参数应该是什么类型",
    "annotated_types": "给类型附加数值范围等校验约束",
    "sqlmodel": "SQLModel：Pydantic 模型与数据库表合二为一",
    "sqlalchemy": "SQLAlchemy 数据库工具包",
    "starlette": "Starlette：FastAPI 底层的 ASGI 工具集",
    "datetime": "日期时间类型，FastAPI 会自动解析与序列化",
    "enum": "枚举类型，把取值限制在固定几个选项里",
    "pathlib": "路径处理，比拼字符串路径更可靠",
    "asyncio": "异步并发工具（sleep、gather 等）",
    "json": "JSON 编解码",
    "os": "读取环境变量等操作系统信息",
    "sys": "解释器信息与命令行参数",
}

_MARKER_NOTES = {
    "Query": "查询参数（URL 里 ? 后面的部分）",
    "Path": "路径参数（URL 路径里占位的那一段）",
    "Body": "请求体参数（POST/PUT 时 JSON 里传）",
    "Header": "请求头参数",
    "Cookie": "Cookie 参数",
    "Form": "表单字段（application/x-www-form-urlencoded）",
    "File": "上传文件参数",
    "Field": "字段约束（默认值、范围、长度等校验）",
}

_CONSTRAINT_NOTES = {
    "gt": "必须大于", "ge": "必须大于等于",
    "lt": "必须小于", "le": "必须小于等于",
    "min_length": "最短长度", "max_length": "最长长度",
    "pattern": "必须匹配正则", "alias": "对外别名",
    "default": "默认值", "default_factory": "默认生成函数",
    "title": "文档标题", "description": "文档说明",
    "example": "文档示例", "examples": "文档示例",
    "deprecated": "已弃用标记",
}


def _balanced(text: str, start: int) -> str:
    """Substring from start through the matching close paren."""
    depth = 0
    quote = ""
    for i in range(start, len(text)):
        ch = text[i]
        if quote:
            if ch == quote and text[i - 1] != "\\":
                quote = ""
            continue
        if ch in "\"'":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    return text[start:]


def _kwargs(text: str) -> dict[str, str]:
    out = {}
    for m in re.finditer(r"(\w+)\s*=\s*([^,()]+(?:\([^)]*\))?)", text):
        out[m.group(1)] = m.group(2).strip()
    return out


def _constraints(args: str) -> str:
    notes = []
    kw = _kwargs(args)
    for key, label in _CONSTRAINT_NOTES.items():
        if key in kw:
            notes.append(f"{label} `{kw[key]}`")
    if "..." in args.split(",")[0]:
        notes.append("`...` 表示必填，不传会返回 422")
    return "；".join(notes)


class _Point:
    def __init__(self, line, cat, prio, fragment, explain):
        self.line = line
        self.cat = cat
        self.prio = prio
        self.fragment = fragment
        self.explain = explain


def _analyze(code: str) -> list[_Point]:
    lines = code.split("\n")
    points: list[_Point] = []
    in_doc = False
    prev_route = False
    seen_class = False

    for idx, raw in enumerate(lines):
        s = raw.strip()
        if not s:
            continue
        if s.startswith(('"""', "'''")):
            if s.count(s[:3]) < 2 or len(s) == 3:
                in_doc = not in_doc
            continue
        if in_doc or s.startswith("#"):
            continue

        def add(cat, prio, fragment, explain):
            fragment = fragment.strip()
            if len(fragment) > 72:
                fragment = fragment[:69].rstrip() + "…"
            points.append(_Point(idx, cat, prio, fragment, explain))

        route = re.match(
            r"@(\w+)\.(get|post|put|patch|delete|head|options|websocket)"
            r"\s*\((.*)", s)
        if route:
            obj, method, args = route.groups()
            path_m = re.search(r"[\"']([^\"']*)[\"']", args)
            path = path_m.group(1) if path_m else ""
            kw = _kwargs(args)
            extra = []
            if "response_model" in kw:
                extra.append(
                    f"`response_model={kw['response_model']}` 控制返回"
                    "结构，多余字段会被过滤掉")
            if "status_code" in kw:
                extra.append(
                    f"成功时默认返回状态码 `{kw['status_code']}`")
            if "tags" in kw:
                extra.append(f"`tags` 把接口归到文档分组 {kw['tags']}")
            if "deprecated" in kw:
                extra.append("`deprecated` 在文档里标记为已弃用")
            if "dependencies" in kw:
                extra.append("`dependencies` 是只执行不取值的依赖"
                             "（如权限检查）")
            if method == "websocket":
                explain = (f"WebSocket 端点 `{path}`：客户端连上后"
                           "保持长连接双向收发消息")
            else:
                explain = (
                    f"路径操作装饰器：把下面函数绑到 "
                    f"`{method.upper()} {path}`，请求命中时调用它"
                    f"（类似 Spring 的 `@{method.capitalize()}Mapping`）")
            if extra:
                explain += "；" + "；".join(extra)
            frag = f"@{obj}.{method}(\"{path}\")" if path else \
                _balanced(s, 0)
            add("route", 100, frag, explain)
            prev_route = True
            continue

        deco = re.match(r"@([\w.]+)", s)
        if deco and not route:
            name = deco.group(1)
            notes = {
                "asynccontextmanager": "把 async 生成器变成异步上下文"
                "管理器，`yield` 前是启动逻辑、后是关闭清理",
                "field_validator": "字段级自定义校验：字段赋值时"
                "先过这个函数，不合格抛 `ValueError`",
                "model_validator": "模型级校验：所有字段都填完后"
                "整体检查（如两个字段不能同时为空）",
                "computed_field": "计算字段：不存数据，序列化时"
                "现算并出现在返回 JSON 里",
                "property": "把方法当属性访问，调用时不加括号",
                "staticmethod": "静态方法，不依赖实例状态，"
                "用类名直接调用",
                "classmethod": "类方法，第一个参数是类本身 `cls`",
                "dataclass": "数据类：自动生成 `__init__`、"
                "`__repr__` 等样板代码",
            }
            if name.endswith("middleware"):
                add("deco", 80, s.split("(")[0],
                    "中间件：在每个请求进出时都执行一遍"
                    "（记录耗时、加响应头等）")
            elif name.endswith("on_event"):
                add("deco", 70, _balanced(s, 0),
                    "应用启动/关闭事件（新写法推荐 lifespan）")
            elif name in notes:
                add("deco", 75, "@" + name, notes[name])
            else:
                add("deco", 70, "@" + name,
                    f"装饰器：把下面函数传给 `{name}`，"
                    "用它返回的包装函数替换原函数，"
                    "调用时先走包装逻辑")
            prev_route = False
            continue

        cls = re.match(r"class\s+(\w+)\s*(?:\(([^)]*)\))?\s*:", s)
        if cls:
            name, bases = cls.group(1), (cls.group(2) or "")
            seen_class = True
            if "BaseModel" in bases:
                explain = (f"数据模型 `{name}`：字段自动做类型校验与"
                           "转换，类似 Java 的 DTO，但校验是内置的")
            elif "SQLModel" in bases and "table=True" in bases:
                explain = (f"数据库表模型 `{name}`：既是校验模型，"
                           "也对应一张真实的表")
            elif "SQLModel" in bases:
                explain = f"SQLModel 模型 `{name}`（未加 table=True，"
                explain += "只做数据校验不建表）"
            elif "BaseSettings" in bases:
                explain = (f"配置模型 `{name}`：字段自动从环境变量/"
                           ".env 读取并校验类型")
            elif "Enum" in bases:
                explain = (f"枚举 `{name}`：取值只能是下面列出的"
                           "几个，传别的值会 422")
            elif bases:
                explain = f"定义类 `{name}`，继承 `{bases}`"
            else:
                explain = f"定义类 `{name}`"
            add("class", 90, s.rstrip(":"), explain)
            prev_route = False
            continue

        fn = re.match(r"(async\s+)?def\s+(\w+)\s*\((.*)", s)
        if fn:
            is_async, name, rest = fn.groups()
            sig = rest
            j = idx
            while ")" not in sig and j + 1 < len(lines):
                j += 1
                sig += " " + lines[j].strip()
            params = sig.split(")")[0]
            names = []
            parts, depth, cur = [], 0, ""
            for ch in params:
                if ch in "([{":
                    depth += 1
                elif ch in ")]}":
                    depth -= 1
                if ch == "," and depth == 0:
                    parts.append(cur); cur = ""
                else:
                    cur += ch
            parts.append(cur)
            for part in parts:
                part = part.strip()
                if not part or part in ("self", "cls", "/", "*"):
                    continue
                pname = re.split(r"[:=]", part)[0].strip().lstrip("*")
                if pname:
                    names.append(pname)
            frag = f"{'async ' if is_async else ''}def {name}(" + \
                (", ".join(names) + ")" if names else ")")
            if prev_route:
                explain = "路径操作函数：请求命中上面的装饰器时执行"
                if names:
                    explain += ("；参数 `" + "`、`".join(names[:5]) +
                                "` 由 FastAPI 按名称与类型判断来源"
                                "（路径/查询/请求体）并自动校验")
                if is_async:
                    explain += "；`async` 表示里面可以 `await` "
                    explain += "而不阻塞其他请求"
            elif name.startswith("test_"):
                explain = f"测试函数 `{name}`：pytest 会自动收集运行"
            elif name == "__init__":
                explain = "构造方法：创建实例时执行，初始化属性"
            elif name == "lifespan":
                explain = ("lifespan：`yield` 前是应用启动时执行，"
                           "`yield` 后是关闭时清理")
            else:
                explain = f"定义函数 `{name}`"
                if names:
                    explain += "，参数 `" + "`、`".join(names[:5]) + "`"
                if is_async:
                    explain += "；`async` 异步函数，调用要 `await`"
            add("def", 85 if prev_route else 65, frag, explain)
            # Depends / parameter markers live in the signature:
            # they are the teaching point, do not lose them.
            for dm in re.finditer(
                    r"\b(Depends|Security|Query|Path|Body|Header|"
                    r"Cookie|Form|File)\s*\(", sig):
                frag2 = _balanced(sig, dm.start())
                inner = frag2[frag2.index("(") + 1:-1].strip()
                if dm.group(1) in ("Depends", "Security"):
                    fn_name = re.split(r"[,(]", inner)[0].strip()
                    if fn_name:
                        add("depends", 95, frag2,
                            f"依赖注入：请求进来先执行 `{fn_name}`，"
                            "把返回值注入这个参数，接口函数不用"
                            "自己重复写这段逻辑")
                else:
                    note = _constraints(inner)
                    explain2 = (f"`{dm.group(1)}` 声明这是" +
                                _MARKER_NOTES[dm.group(1)])
                    if note:
                        explain2 += "；" + note
                    add("marker", 88, frag2, explain2)
            prev_route = False
            continue
        prev_route = False

        app = re.match(r"(\w+)\s*=\s*(FastAPI|APIRouter)\s*\((.*)", s)
        if app:
            var, kind, args = app.groups()
            kw = _kwargs(args)
            if kind == "FastAPI":
                explain = (f"创建 FastAPI 应用实例 `{var}`，所有接口"
                           "都挂在它上面，服务器运行找的就是它")
                if "title" in kw:
                    explain += f"；`title` 是文档页标题 {kw['title']}"
                if "lifespan" in kw:
                    explain += "；`lifespan` 指定启动/关闭逻辑"
                if "dependencies" in kw:
                    explain += "；`dependencies` 是全局依赖，"
                    explain += "每个请求都先执行"
            else:
                explain = (f"创建子路由 `{var}`，最后用 "
                           "`include_router` 挂到主应用")
                if "prefix" in kw:
                    explain += f"；`prefix={kw['prefix']}` 给下面"
                    explain += "所有路径统一加前缀"
                if "tags" in kw:
                    explain += f"；`tags` 文档分组 {kw['tags']}"
            add("app", 85, f"{var} = {kind}(...)"
                if args.strip().rstrip(")").strip()
                else f"{var} = {kind}()", explain)
            continue

        inc = re.search(r"\.include_router\(([^)]*)\)", s)
        if inc:
            add("app", 80, _balanced(s, s.index("include_router") - 1)
                if False else "include_router(" + inc.group(1) + ")",
                "把子路由的全部接口挂到主应用上，"
                "prefix/tags 在这里也能统一加")
            continue
        if ".add_middleware(" in s:
            mw = re.search(r"add_middleware\((\w+)", s)
            name = mw.group(1) if mw else "中间件"
            note = ("CORS 跨域：允许浏览器从别的域名调用接口，"
                    "`allow_origins` 写允许的来源"
                    if name == "CORSMiddleware" else
                    "给每个请求统一加一层处理")
            add("app", 85, f"add_middleware({name}, ...)", note)
            continue
        if ".mount(" in s:
            add("app", 80, _balanced(s, s.index("mount") - 1)[1:]
                if False else s.split("=")[-1].strip(),
                "挂载静态文件目录：该路径下的请求直接返回文件，"
                "不走接口函数")
            continue

        dep = re.search(r"\b(Depends|Security)\s*\(", s)
        if dep:
            frag = _balanced(s, dep.start())
            inner = frag[frag.index("(") + 1:-1].strip()
            if not inner:
                joined = " ".join(
                    ln.strip() for ln in lines[idx:idx + 4])
                m2 = re.search(r"\b(?:Depends|Security)\s*\(", joined)
                if m2:
                    frag = _balanced(joined, m2.start())
                    inner = frag[frag.index("(") + 1:-1].strip()
            fn_name = re.split(r"[,(]", inner)[0].strip()
            if not fn_name:
                continue
            if dep.group(1) == "Security":
                explain = (f"安全依赖：先执行 `{fn_name}` 做认证/"
                           "授权检查，通过才进接口函数")
                if "scopes" in inner:
                    explain += "；`scopes` 是要求的权限范围"
            else:
                explain = (f"依赖注入：请求进来先执行 `{fn_name}`，"
                           "把它的返回值注入这个参数，接口函数"
                           "不用自己重复写这段逻辑")
            add("depends", 95, frag, explain)
            continue

        marker = re.search(
            r"\b(Query|Path|Body|Header|Cookie|Form|File|Field)\s*\(", s)
        if marker:
            frag = _balanced(s, marker.start())
            args = frag[frag.index("(") + 1:-1]
            note = _constraints(args)
            explain = f"`{marker.group(1)}` 声明这是" + \
                _MARKER_NOTES[marker.group(1)]
            if note:
                explain += "；" + note
            add("marker", 88, frag, explain)
            continue

        if re.match(r"raise\s+HTTPException", s):
            kw = _kwargs(s)
            status = kw.get("status_code", "错误码")
            explain = (f"主动中断请求并返回 {status} 错误，"
                       "`detail` 会出现在响应 JSON 里；"
                       "后面的代码不再执行")
            add("raise", 80, _balanced(s, s.index("HTTPException")),
                explain)
            continue
        if re.match(r"raise\s+\w+", s):
            exc = re.match(r"raise\s+(\w+)", s).group(1)
            add("raise", 60, "raise " + exc,
                f"抛出 `{exc}` 异常，交给上层 except 或框架处理")
            continue

        if re.search(r"\byield\b", s) and not s.startswith("yield from"):
            if "StreamingResponse" in code or "EventSource" in code:
                explain = ("逐条产出数据：每 `yield` 一条就立刻"
                           "发给客户端，不等全部生成完")
            else:
                explain = ("`yield` 把值交出去后函数暂停；依赖里"
                           "用它做收尾清理（请求结束后继续执行"
                           "`yield` 后面的代码），类似 try/finally")
            add("yield", 80, s, explain)
            continue

        oauth = re.search(r"OAuth2PasswordBearer\s*\(([^)]*)\)", s)
        if oauth:
            kw = _kwargs(oauth.group(1))
            explain = ("声明 OAuth2 密码模式：从请求头 "
                       "`Authorization: Bearer <token>` 取 token")
            if "tokenUrl" in kw:
                explain += f"；`tokenUrl={kw['tokenUrl']}` 是"
                explain += "登录拿 token 的接口"
            add("security", 90, _balanced(s, oauth.start()), explain)
            continue
        if "HTTPBearer" in s or "HTTPBasic" in s:
            kind = "HTTPBearer" if "HTTPBearer" in s else "HTTPBasic"
            add("security", 85, kind + "()",
                f"`{kind}` 安全方案：从请求头取凭据，"
                "没带或不对返回 401")
            continue

        if "TestClient(" in s:
            add("test", 85, _balanced(s, s.index("TestClient")),
                "测试客户端：不用真起服务器，直接在进程内调用"
                "应用发请求")
            continue
        call = re.search(r"\bclient\.(get|post|put|patch|delete)\s*\(",
                         s)
        if call:
            add("test", 75, _balanced(s, call.start()),
                f"测试里发一个 {call.group(1).upper()} 请求，"
                "拿到响应后断言状态码和 JSON")
            continue
        if s.startswith("assert "):
            add("test", 70, s,
                "断言：条件不成立测试就失败，"
                "用来锁住接口的预期行为")
            continue

        if "create_engine(" in s:
            add("db", 80, s.split("=")[-1].strip(),
                "创建数据库引擎：管理连接池，"
                "后面的 Session 都从它拿连接")
            continue
        if re.search(r"\bsession\.(exec|execute|scalar|scalars)\s*\(",
                     s) or "select(" in s and "session" in s:
            add("db", 80, s,
                "执行查询：`select(...)` 拼查询条件，"
                "结果是模型对象列表")
            continue
        if re.search(r"\bsession\.(add|commit|refresh|delete|rollback)"
                     r"\s*\(", s):
            verb = re.search(r"session\.(\w+)", s).group(1)
            notes = {
                "add": "把对象加入会话，等待提交写库",
                "commit": "提交事务：改动真正写进数据库",
                "refresh": "从数据库刷新对象（拿到自增 id 等）",
                "delete": "标记删除，commit 后真正删掉",
                "rollback": "回滚事务，撤销未提交的改动",
            }
            add("db", 75, s, notes.get(verb, "数据库会话操作"))
            continue
        if ".add_task(" in s:
            add("bg", 85, _balanced(s, s.index("add_task") - 1)[1:]
                if False else s,
                "后台任务：先把响应发给客户端，"
                "这个函数随后在后台执行（如发邮件）")
            continue
        if "Jinja2Templates(" in s:
            add("app", 75, _balanced(s, s.index("Jinja2Templates")),
                "模板引擎：指向模板目录，接口返回渲染好的 HTML")
            continue
        if "TemplateResponse(" in s:
            add("return", 75, s,
                "用模板渲染 HTML 响应，第二个参数是传给模板的数据")
            continue

        await_m = re.search(
            r"await\s+([\w.]+)\s*\(", s)
        if await_m:
            target = await_m.group(1)
            notes = {
                "websocket.accept": "接受 WebSocket 连接，"
                "之后才能收发消息",
                "websocket.send_text": "通过 WebSocket 给客户端"
                "发一条文本消息",
                "websocket.receive_text": "等客户端发来一条消息"
                "（等待时不阻塞其他连接）",
                "request.json": "读取请求体并解析成 JSON",
                "request.body": "读取原始请求体字节",
                "request.form": "读取表单数据",
                "asyncio.sleep": "异步等待：等待期间事件循环"
                "去处理其他请求，不占线程",
                "asyncio.gather": "并发跑多个协程，全部完成"
                "后一起返回结果",
            }
            if target in notes:
                add("await", 80, _balanced(s, await_m.start()),
                    notes[target])
                continue

        with_m = re.match(r"(async\s+)?with\s+(.+?)(?:\s+as\s+\w+)?:$",
                          s)
        if with_m:
            expr = with_m.group(2)
            if "Session" in expr:
                explain = ("打开数据库会话，块结束自动关闭，"
                           "不用手动 close")
            elif "open(" in expr:
                explain = "打开文件，块结束自动关闭"
            elif "lifespan" in expr or "TestClient" in expr:
                explain = ("进入上下文时触发生命周期启动逻辑，"
                           "退出时执行关闭清理")
            else:
                explain = ("上下文管理器：进入时准备、退出时"
                           "自动清理（关文件/连接等）")
            add("with", 65, s.rstrip(":"), explain)
            continue

        if s.startswith(("try:", "except", "finally:")):
            notes = {"try": "把可能出错的代码放进来，"
                     "出错跳到 except 而不是崩溃",
                     "except": "捕获上面 try 里抛出的异常并处理",
                     "finally": "不管成功失败都执行的收尾代码"}
            key = s.split(":")[0].split()[0]
            add("try", 60, s.rstrip(":"), notes.get(key, "异常处理"))
            continue

        field = re.match(r"(\w+)\s*:\s*([^=]+?)(?:\s*=\s*(.+))?$", s)
        if field and seen_class and raw[:1] in (" ", "\t"):
            name, typ, default = field.groups()
            if name.startswith("_") or typ.strip().startswith("ClassVar"):
                continue
            explain = f"字段 `{name}`，类型 `{typ.strip()}`"
            if default is None:
                explain += "；没有默认值 = 必填，缺了返回 422"
            elif "Field(" in default:
                explain += "；约束见上面的 Field"
            else:
                explain += f"；默认值 `{default.strip()}`，可不传"
            if "Optional" in typ or "| None" in typ:
                explain += "；允许为 None"
            add("field", 70, s, explain)
            continue

        ret = re.match(r"return\s+(.+)", s)
        if ret:
            value = ret.group(1)
            in_api = bool(re.search(
                r"FastAPI|APIRouter|@\w+\.(get|post|put|patch|"
                r"delete|websocket)", code))
            if value.startswith("{") and in_api:
                explain = ("返回 dict，FastAPI 自动转成 JSON 响应，"
                           "不用手动序列化")
                prio = 70
            elif re.match(r"(JSONResponse|Response|"
                          r"StreamingResponse|PlainTextResponse|"
                          r"HTMLResponse|RedirectResponse|"
                          r"FileResponse)\b", value):
                explain = ("直接返回响应对象，绕过自动序列化，"
                           "状态码/响应头自己控制")
                prio = 75
            elif re.match(r"\w+\(", value):
                explain = ("返回模型/对象，按 response_model "
                           "序列化成 JSON")
                prio = 55
            elif in_api:
                explain = "返回结果，FastAPI 按声明的响应模型序列化"
                prio = 45
            else:
                explain = "把结果返回给调用方，函数到此结束"
                prio = 45
            add("return", prio, s, explain)
            continue

        imp = re.match(r"from\s+([\w.]+)\s+import\s+(.+)", s)
        imp2 = re.match(r"import\s+([\w.]+)", s)
        if imp or imp2:
            mod = (imp or imp2).group(1)
            top = mod.split(".")[0]
            note = _MODULE_NOTES.get(top, f"导入 `{mod}` 模块的功能")
            names = imp.group(2).strip("()") if imp else mod
            add("import", 35, s, f"{note}（`{names}`）")
            continue

        if re.match(r"for\s+\w+.*\bin\b.*:$", s):
            add("loop", 50, s.rstrip(":"),
                "遍历每一项逐个处理")
            continue
        if s.startswith("if __name__"):
            add("main", 55, s.rstrip(":"),
                "只有直接运行这个文件时才执行下面代码，"
                "被 import 时不执行")
            continue
        comp = re.match(r"(\w+)\s*=\s*[\[{].*\bfor\b.*\bin\b", s)
        if comp:
            add("comp", 55, s,
                "推导式：一行把遍历+筛选+变换写完，生成新集合")
            continue

    # Selection: category caps, priority first, then code order.
    caps = {"import": 1, "route": 2, "def": 2, "return": 1,
            "class": 2, "marker": 2, "field": 2, "depends": 2,
            "test": 2, "db": 2, "await": 2}
    chosen: list[_Point] = []
    counts: dict[str, int] = {}
    seen_frag: set[str] = set()
    for p in sorted(points, key=lambda p: (-p.prio, p.line)):
        if len(chosen) >= 5:
            break
        if counts.get(p.cat, 0) >= caps.get(p.cat, 2):
            continue
        if p.fragment in seen_frag:
            continue
        chosen.append(p)
        counts[p.cat] = counts.get(p.cat, 0) + 1
        seen_frag.add(p.fragment)
    chosen.sort(key=lambda p: p.line)
    return chosen


def _explain_html(text: str) -> str:
    out = html.escape(text)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", out)


def auto_annot_html(code: str, lang: str) -> str | None:
    """Annotation diagram HTML for a code block, or None to skip."""
    if lang.lower() not in ("python", "py"):
        return None
    lines = code.split("\n")
    nonempty = [ln for ln in lines if ln.strip()]
    if len(nonempty) < 2:
        return None
    # Mostly-placeholder or shell transcript: nothing to teach.
    if sum(1 for ln in nonempty if ln.strip() in ("...", "pass")) \
            > len(nonempty) // 2:
        return None
    points = _analyze(code)
    if len(points) < 2 or max(p.prio for p in points) < 60:
        return None

    rows = []
    legend = []
    prev_line = None
    for i, p in enumerate(points):
        color, rgba = _COLORS[i % 5], _RGBA[i % 5]
        if prev_line is not None and p.line > prev_line + 1:
            rows.append(
                '<div style="color:var(--muted);text-align:center;'
                'line-height:1.4">⋯</div>')
        prev_line = p.line
        raw = lines[p.line]
        indent = raw[:len(raw) - len(raw.lstrip())]
        stripped = raw.strip()
        frag = p.fragment.rstrip("…")
        box_style = (
            f"border:2.5px dashed {color};border-radius:7px;"
            f"padding:2px 6px;font-weight:700;background:{rgba};"
            f"color:{color}")
        if frag and frag in stripped:
            before, after = stripped.split(frag, 1)
            if len(after) > 28:
                after = after[:25] + "…"
            cell = (html.escape(before) +
                    f'<span style="{box_style}">'
                    f"{html.escape(frag)}</span>" +
                    html.escape(after))
        else:
            shown = stripped if len(stripped) <= 76 else \
                stripped[:73] + "…"
            cell = (f'<span style="{box_style}">'
                    f"{html.escape(shown)}</span>")
        rows.append("&nbsp;" * len(indent) + cell + "<br>")
        legend.append(
            '<div style="display:flex;gap:9px;align-items:flex-start">'
            f'<span style="flex:none;width:16px;height:16px;'
            f"border:2.5px dashed {color};border-radius:5px;"
            f'margin-top:4px;background:{rgba}"></span>'
            f'<span><b style="color:{color}">'
            f"{html.escape(p.fragment)}</b>："
            f"{_explain_html(p.explain)}</span></div>")

    return (
        '<div class="code-annot" data-legend-title="这段代码的作用" '
        'style="margin:0 0 18px;text-align:center">'
        '<div style="font-family:var(--font-code);font-size:13.5px;'
        "line-height:2.1;background:var(--code-bg);"
        "border:1px solid var(--border);border-radius:12px;"
        "padding:14px 18px;overflow-x:auto;white-space:nowrap;"
        'display:inline-block;text-align:left;max-width:100%">'
        + "\n".join(rows) +
        "</div>"
        '<div style="margin-top:12px;display:grid;gap:8px;'
        'line-height:1.6;text-align:left">'
        + "\n".join(legend) +
        "</div></div>"
    )
