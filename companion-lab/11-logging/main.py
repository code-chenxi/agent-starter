# 运行：python companion-lab/11-logging/main.py
"""配套知识 04-logging：演示分级日志、格式与异常堆栈。"""

import io
import logging


def main() -> None:
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s", datefmt="%H:%M:%S")
    )
    logger = logging.getLogger("demo.agent")
    logger.setLevel(logging.DEBUG)
    logger.handlers = [handler]
    logger.propagate = False

    logger.debug("调试细节：prompt 长度=%d", 128)
    logger.info("agent step=%d tool=%s", 1, "get_weather")
    logger.warning("LLM 调用重试第 %d 次", 2)
    try:
        raise ValueError("模拟模型返回格式错误")
    except ValueError:
        logger.exception("处理模型回复失败")

    output = stream.getvalue()
    print(output)

    for keyword in ["DEBUG", "INFO", "WARNING", "ERROR", "Traceback", "ValueError"]:
        assert keyword in output, f"日志缺少 {keyword}"
    print("断言通过：五级日志与异常堆栈均正确输出")


if __name__ == "__main__":
    main()
