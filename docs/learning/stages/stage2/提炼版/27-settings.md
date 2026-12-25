# 配置与环境变量 ⭐

清单：[阶段2 27-settings](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/settings/（MIT 许可）

## 本节目标

- 能写 Settings + get_settings + Depends 全套
- 能说清 .env/.env.example/真实环境变量的优先级与提交规则
- 能列出本项目接真模型时的配置清单与密钥卫生动作

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>



</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

**配置从环境变量读、用模型校验、密钥不进代码不进日志；配置错了启动就爆，别带病运行。**

- 改了环境变量不生效：lru_cache 缓存了旧配置，重启进程或清缓存。
- 把 key 写进代码默认值或提交 .env，等于公开密钥，必须轮换。
