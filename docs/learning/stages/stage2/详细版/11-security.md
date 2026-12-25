# 安全进阶

清单：[阶段2 11-security](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/security/（MIT 许可）

## 本节目标

- 能用 APIKeyHeader 保护接口
- 分清取凭证与验凭证
- 知道可选鉴权怎么写

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **Security 是带声明的 Depends**：额外把安全方案写进 OpenAPI，文档页出现 Authorize 按钮
- **凭证位置三选一**：Header、Query、Cookie 各有 APIKey 类；密钥放 Header 最常见
- **取凭证与验凭证分开**：方案类只负责取出字符串，校验逻辑写在你的依赖函数里
- **auto_error 控制报错**：关掉后取不到凭证返回 None，自己决定抛 401 还是放行匿名
- **401 要带 WWW-Authenticate**：告诉客户端该用什么方式认证，规范要求
- **别自创凭证格式**：Bearer、Basic、APIKey 都是标准，客户端工具都认识

</details>

### 附加特性 { #additional-features }

除 [教程 - 用户指南: 安全性](https://fastapi.tiangolo.com/zh/..tutorial/security/index/) 中涵盖的功能之外，还有一些额外的功能来处理安全性。

> **提示：提示**
>
>
> 接下来的章节**并不一定是 "高级的"**。
>
> 而且对于你的使用场景来说，解决方案很可能就在其中。
>

### 先阅读教程 { #read-the-tutorial-first }

接下来的部分假设你已经阅读了主要的 [教程 - 用户指南: 安全性](https://fastapi.tiangolo.com/zh/..tutorial/security/index/)。

它们都基于相同的概念，但支持一些额外的功能。

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
api_key = APIKeyHeader(name=&#x27;X-API-Key&#x27;)<br>
<br>
def check(key: str = <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Security</span>(api_key)):<br>
&nbsp;&nbsp;&nbsp;&nbsp;if key != os.environ[&#x27;API_KEY&#x27;]:<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise HTTPException(<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">401</span>)
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">Security 是带声明的 Depends</b>：额外把安全方案写进 OpenAPI，文档页出现 Authorize 按钮</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">401 要带 WWW-Authenticate</b>：告诉客户端该用什么方式认证，规范要求</span></div>
</div>
</div>

## 一问一答

**问**：Security 比 Depends 多什么？

<details><summary>看答案</summary>
把安全方案声明进 OpenAPI。
</details>

**问**：API Key 放哪最稳妥？

<details><summary>看答案</summary>
Header，别放 query。
</details>

**问**：auto_error=False 用在哪？

<details><summary>看答案</summary>
可选鉴权/匿名放行。
</details>

## 项目对照（agent-starter）

对照 agent-starter：内部工具接口用 APIKeyHeader('X-API-Key')；用户登录走 OAuth2+JWT（阶段1 38节）；两者可并存，接口按需选依赖。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

安全方案本质是特殊依赖：APIKey、HTTPBearer、OAuth2 各声明一种凭证长相，框架负责从请求里取、文档里展示。

- 密钥写死在代码里并提交
- 401 不带 WWW-Authenticate 头

## 本章自检

- [ ] 能用 APIKeyHeader 保护接口
- [ ] 分清取凭证与验凭证
- [ ] 知道可选鉴权怎么写
- [ ] 示例 `examples/stage2/11_security.py` 能独立跑通并看懂每条断言
