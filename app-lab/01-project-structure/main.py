# 运行：python app-lab/01-project-structure/main.py
"""阶段 2 应用开发 · 01：项目结构与配置管理（纯标准库）。

演示三件事：分层目录各管一段、配置只从环境变量归口读取并在启动时
校验、密钥不出现在 repr/日志里。对应项目代码：app/core/config.py
的 Settings / Settings.from_env() 与 app/main.py 的 create_app()。
真实项目常用 pydantic-settings 做同样的事，这里用 dataclass 等价演示。
"""

from dataclasses import dataclass, field
from typing import Mapping

# 分层：路由只做 HTTP 翻译，业务在 service，存储在 repository，
# 配置在 core。依赖方向单向向下，下层不知道上层存在。
LAYERS = {
    "app/main.py": "入口：create_app() 组装依赖、挂路由与中间件",
    "app/core/": "配置、鉴权、错误信封等横切设施",
    "app/agent/": "业务：Agent 循环与服务层",
    "app/persistence/": "存储：repository 隔离 SQL",
    "app/models/": "外部模型客户端（契约与实现分离）",
    "tests/": "离线测试，注入假依赖",
}


@dataclass(frozen=True, slots=True)
class Settings:
    """不可变配置：构造即校验，坏配置启动时就响亮失败。"""

    model_mode: str = "auto"
    database_path: str = "data/agent.db"
    max_agent_steps: int = 6
    # repr=False：打印配置时密钥不外泄（项目里靠自定义处理，原理相同）
    model_api_key: str = field(default="", repr=False)

    def __post_init__(self) -> None:
        if self.model_mode not in {"auto", "mock", "real"}:
            raise ValueError(f"model_mode 不合法：{self.model_mode!r}")
        if isinstance(self.max_agent_steps, bool) or not (
            1 <= self.max_agent_steps <= 20
        ):
            raise ValueError("max_agent_steps 必须在 1..20")
        if not self.database_path.strip():
            raise ValueError("database_path 不能为空")

    @property
    def effective_model_mode(self) -> str:
        """auto/real 无 Key 时回退 mock，保证零配置能起服务。"""
        if self.model_mode == "mock" or not self.model_api_key:
            return "mock"
        return "real"

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> "Settings":
        """唯一读环境变量的地方；其余代码只拿 Settings 对象。"""
        raw_steps = env.get("AGENT_AGENT_MAX_STEPS", "").strip()
        return cls(
            model_mode=env.get("AGENT_MODEL_MODE", "auto").strip().lower()
            or "auto",
            database_path=env.get("AGENT_DATABASE_PATH") or "data/agent.db",
            max_agent_steps=int(raw_steps) if raw_steps else 6,
            model_api_key=env.get("AGENT_MODEL_API_KEY", ""),
        )


def main() -> None:
    default = Settings.from_env({})
    assert default.effective_model_mode == "mock"  # 无 Key 回退 mock
    real = Settings.from_env(
        {"AGENT_MODEL_MODE": "real", "AGENT_MODEL_API_KEY": "sk-demo",
         "AGENT_AGENT_MAX_STEPS": "9"}
    )
    assert real.effective_model_mode == "real" and real.max_agent_steps == 9
    assert "sk-demo" not in repr(real)  # 密钥不进 repr/日志
    for bad_env in ({"AGENT_MODEL_MODE": "prod"},
                    {"AGENT_AGENT_MAX_STEPS": "99"},
                    {"AGENT_AGENT_MAX_STEPS": "abc"}):
        try:
            Settings.from_env(bad_env)
        except ValueError:
            pass
        else:
            raise AssertionError(f"坏配置应启动失败：{bad_env}")
    for path, role in LAYERS.items():
        print(f"{path:<20} {role}")
    print("断言通过：配置归口、启动校验、密钥不外泄、模式回退")
    print("下一步：读 app/core/config.py 的 Settings.from_env 对照真实实现")


if __name__ == "__main__":
    main()
