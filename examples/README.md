# 学习示例代码

自学用的可运行示例，和 `docs/` 里的讲解文档配套：文档讲原理，这里跑代码。目录与学习阶段对应，以后新阶段只往这里加子目录，不平铺到仓库根目录。

```text
examples/
├── stage0/    # 阶段 0 前置基础
├── stage1/    # 阶段 1 官方教程
├── stage2/    # 阶段 2 进阶主题
├── stage3/    # 阶段 3 部署
└── stage4/    # 阶段 4 配套知识
```

## 怎么跑

在 openidea 里打开示例文件，确认解释器是项目 `.venv`，点编辑器左侧绿色三角运行即可。每个文件都是独立脚本；阶段 0 只用标准库，阶段 1 起需要项目 `.venv` 里的 fastapi 等依赖，不依赖项目代码，改坏了不影响 `app.py` 和测试。

建议看法：先读配套文档，再运行代码对照输出；代码里标了「先预测」的地方，先猜结果再看输出。练习题在配套文档末尾，答案折叠在题后。

| 阶段 | 示例 | 配套文档 |
|---|---|---|
| 阶段 0-01 | [01_variables_and_types.py](stage0/01_variables_and_types.py) | [变量和简单的数据类型](../docs/learning/stages/stage0/提炼版/01-variables-and-types.md) |
| 阶段 0-02 | [02_lists.py](stage0/02_lists.py) | [列表](../docs/learning/stages/stage0/提炼版/02-lists.md) |
| 阶段 0-03 | [03_if_statements.py](stage0/03_if_statements.py) | [if 语句](../docs/learning/stages/stage0/提炼版/03-if-statements.md) |
| 阶段 0-04 | [04_dictionaries.py](stage0/04_dictionaries.py) | [字典](../docs/learning/stages/stage0/提炼版/04-dictionaries.md) |
| 阶段 0-05 | [05_input_and_while.py](stage0/05_input_and_while.py) | [用户输入和 while 循环](../docs/learning/stages/stage0/提炼版/05-input-and-while.md) |
| 阶段 0-06 | [06_functions.py](stage0/06_functions.py) | [函数](../docs/learning/stages/stage0/提炼版/06-functions.md) |
| 阶段 0-07 | [07_type_annotations.py](stage0/07_type_annotations.py) | [类型注解](../docs/learning/stages/stage0/提炼版/07-type-annotations.md) |
| 阶段 0-08 | [08_classes.py](stage0/08_classes.py) | [类与对象、继承](../docs/learning/stages/stage0/提炼版/08-classes.md) |
| 阶段 0-09 | [09_decorators.py](stage0/09_decorators.py) | [装饰器原理](../docs/learning/stages/stage0/提炼版/09-decorators.md) |
| 阶段 0-10 | [10_exceptions.py](stage0/10_exceptions.py) | [异常处理](../docs/learning/stages/stage0/提炼版/10-exceptions.md) |
| 阶段 0-11 | [11_context_managers.py](stage0/11_context_managers.py) | [上下文管理器 with](../docs/learning/stages/stage0/提炼版/11-context-managers.md) |
| 阶段 0-12 | [12_generators.py](stage0/12_generators.py) | [生成器与迭代器](../docs/learning/stages/stage0/提炼版/12-generators.md) |
| 阶段 0-13 | [13_async.py](stage0/13_async.py) | [async/await 与事件循环](../docs/learning/stages/stage0/提炼版/13-async.md) |
| 阶段 0-14 | [14_modules.py](stage0/14_modules.py) | [模块与包、导入机制](../docs/learning/stages/stage0/提炼版/14-modules.md) |
| 阶段 0-15 | [15_venv.py](stage0/15_venv.py) | [虚拟环境与包管理](../docs/learning/stages/stage0/提炼版/15-venv.md) |
| 阶段 0-16 | [16_http.py](stage0/16_http.py) | [HTTP 协议](../docs/learning/stages/stage0/提炼版/16-http.md) |
| 阶段 0-17 | [17_json.py](stage0/17_json.py) | [JSON 数据格式](../docs/learning/stages/stage0/提炼版/17-json.md) |
| 阶段 0-18 | [18_rest.py](stage0/18_rest.py) | [REST 接口设计概念](../docs/learning/stages/stage0/提炼版/18-rest.md) |
| 阶段 0-19 | [19_pydantic.py](stage0/19_pydantic.py) | [Pydantic 基础](../docs/learning/stages/stage0/提炼版/19-pydantic.md) |
| 阶段 0-20 | [20_cli_git.py](stage0/20_cli_git.py) | [命令行与 Git 基础](../docs/learning/stages/stage0/提炼版/20-cli-git.md) |

## 阶段 1 示例

| 编号 | 示例 | 配套文档 |
|---|---|---|
| 00-async | [00_async.py](stage1/00_async.py) | [异步入门 async/await](../docs/learning/stages/stage1/提炼版/00-async.md) |
| 00-tutorial | [00_tutorial.py](stage1/00_tutorial.py) | [教程总览](../docs/learning/stages/stage1/提炼版/00-tutorial.md) |
| 01-first-steps | [01_first_steps.py](stage1/01_first_steps.py) | [第一步：创建应用与第一个接口](../docs/learning/stages/stage1/提炼版/01-first-steps.md) |
| 02-path-params | [02_path_params.py](stage1/02_path_params.py) | [路径参数](../docs/learning/stages/stage1/提炼版/02-path-params.md) |
| 03-query-params | [03_query_params.py](stage1/03_query_params.py) | [查询参数](../docs/learning/stages/stage1/提炼版/03-query-params.md) |
| 04-body | [04_body.py](stage1/04_body.py) | [请求体](../docs/learning/stages/stage1/提炼版/04-body.md) |
| 05-query-params-str-validations | [05_query_params_str_validations.py](stage1/05_query_params_str_validations.py) | [查询参数字符串校验](../docs/learning/stages/stage1/提炼版/05-query-params-str-validations.md) |
| 06-path-params-numeric-validations | [06_path_params_numeric_validations.py](stage1/06_path_params_numeric_validations.py) | [路径参数数值校验](../docs/learning/stages/stage1/提炼版/06-path-params-numeric-validations.md) |
| 07-query-param-models | [07_query_param_models.py](stage1/07_query_param_models.py) | [查询参数模型](../docs/learning/stages/stage1/提炼版/07-query-param-models.md) |
| 08-body-multiple-params | [08_body_multiple_params.py](stage1/08_body_multiple_params.py) | [请求体多参数](../docs/learning/stages/stage1/提炼版/08-body-multiple-params.md) |
| 09-body-fields | [09_body_fields.py](stage1/09_body_fields.py) | [请求体字段 Field](../docs/learning/stages/stage1/提炼版/09-body-fields.md) |
| 10-body-nested-models | [10_body_nested_models.py](stage1/10_body_nested_models.py) | [嵌套模型](../docs/learning/stages/stage1/提炼版/10-body-nested-models.md) |
| 11-schema-extra-example | [11_schema_extra_example.py](stage1/11_schema_extra_example.py) | [Schema 示例数据](../docs/learning/stages/stage1/提炼版/11-schema-extra-example.md) |
| 12-extra-data-types | [12_extra_data_types.py](stage1/12_extra_data_types.py) | [额外数据类型](../docs/learning/stages/stage1/提炼版/12-extra-data-types.md) |
| 13-cookie-params | [13_cookie_params.py](stage1/13_cookie_params.py) | [Cookie 参数](../docs/learning/stages/stage1/提炼版/13-cookie-params.md) |
| 14-header-params | [14_header_params.py](stage1/14_header_params.py) | [请求头参数](../docs/learning/stages/stage1/提炼版/14-header-params.md) |
| 15-cookie-param-models | [15_cookie_param_models.py](stage1/15_cookie_param_models.py) | [Cookie 参数模型](../docs/learning/stages/stage1/提炼版/15-cookie-param-models.md) |
| 16-header-param-models | [16_header_param_models.py](stage1/16_header_param_models.py) | [请求头参数模型](../docs/learning/stages/stage1/提炼版/16-header-param-models.md) |
| 17-response-model | [17_response_model.py](stage1/17_response_model.py) | [响应模型](../docs/learning/stages/stage1/提炼版/17-response-model.md) |
