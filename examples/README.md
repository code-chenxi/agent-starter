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
| 18-extra-models | [18_extra_models.py](stage1/18_extra_models.py) | [额外模型](../docs/learning/stages/stage1/提炼版/18-extra-models.md) |
| 19-response-status-code | [19_response_status_code.py](stage1/19_response_status_code.py) | [响应状态码](../docs/learning/stages/stage1/提炼版/19-response-status-code.md) |
| 20-request-forms | [20_request_forms.py](stage1/20_request_forms.py) | [表单请求](../docs/learning/stages/stage1/提炼版/20-request-forms.md) |
| 21-request-form-models | [21_request_form_models.py](stage1/21_request_form_models.py) | [表单模型](../docs/learning/stages/stage1/提炼版/21-request-form-models.md) |
| 22-request-files | [22_request_files.py](stage1/22_request_files.py) | [文件上传](../docs/learning/stages/stage1/提炼版/22-request-files.md) |
| 23-request-forms-and-files | [23_request_forms_and_files.py](stage1/23_request_forms_and_files.py) | [表单与文件](../docs/learning/stages/stage1/提炼版/23-request-forms-and-files.md) |
| 24-handling-errors | [24_handling_errors.py](stage1/24_handling_errors.py) | [错误处理](../docs/learning/stages/stage1/提炼版/24-handling-errors.md) |
| 25-path-operation-configuration | [25_path_operation_configuration.py](stage1/25_path_operation_configuration.py) | [路径操作配置](../docs/learning/stages/stage1/提炼版/25-path-operation-configuration.md) |
| 26-encoder | [26_encoder.py](stage1/26_encoder.py) | [JSON 编码器 jsonable_encoder](../docs/learning/stages/stage1/提炼版/26-encoder.md) |
| 27-body-updates | [27_body_updates.py](stage1/27_body_updates.py) | [请求体更新 PUT/PATCH](../docs/learning/stages/stage1/提炼版/27-body-updates.md) |
| 28-dependencies | [28_dependencies.py](stage1/28_dependencies.py) | [依赖注入入门](../docs/learning/stages/stage1/提炼版/28-dependencies.md) |
| 29-dependencies-classes-as-dependencies | [29_dependencies_classes_as_dependencies.py](stage1/29_dependencies_classes_as_dependencies.py) | [类作为依赖](../docs/learning/stages/stage1/提炼版/29-dependencies-classes-as-dependencies.md) |
| 30-dependencies-sub-dependencies | [30_dependencies_sub_dependencies.py](stage1/30_dependencies_sub_dependencies.py) | [子依赖](../docs/learning/stages/stage1/提炼版/30-dependencies-sub-dependencies.md) |
| 31-dependencies-dependencies-in-path-operation-decorators | [31_dependencies_dependencies_in_path_operation_decorators.py](stage1/31_dependencies_dependencies_in_path_operation_decorators.py) | [装饰器中的依赖](../docs/learning/stages/stage1/提炼版/31-dependencies-dependencies-in-path-operation-decorators.md) |
| 32-dependencies-global-dependencies | [32_dependencies_global_dependencies.py](stage1/32_dependencies_global_dependencies.py) | [全局依赖](../docs/learning/stages/stage1/提炼版/32-dependencies-global-dependencies.md) |
| 33-dependencies-dependencies-with-yield | [33_dependencies_dependencies_with_yield.py](stage1/33_dependencies_dependencies_with_yield.py) | [yield 依赖（资源释放）](../docs/learning/stages/stage1/提炼版/33-dependencies-dependencies-with-yield.md) |
| 34-security | [34_security.py](stage1/34_security.py) | [安全总览](../docs/learning/stages/stage1/提炼版/34-security.md) |
| 35-security-first-steps | [35_security_first_steps.py](stage1/35_security_first_steps.py) | [安全第一步 OAuth2 密码模式](../docs/learning/stages/stage1/提炼版/35-security-first-steps.md) |
| 36-security-get-current-user | [36_security_get_current_user.py](stage1/36_security_get_current_user.py) | [获取当前用户](../docs/learning/stages/stage1/提炼版/36-security-get-current-user.md) |
| 37-security-simple-oauth2 | [37_security_simple_oauth2.py](stage1/37_security_simple_oauth2.py) | [简单 OAuth2](../docs/learning/stages/stage1/提炼版/37-security-simple-oauth2.md) |
| 38-security-oauth2-jwt | [38_security_oauth2_jwt.py](stage1/38_security_oauth2_jwt.py) | [OAuth2 与 JWT](../docs/learning/stages/stage1/提炼版/38-security-oauth2-jwt.md) |
| 39-middleware | [39_middleware.py](stage1/39_middleware.py) | [中间件](../docs/learning/stages/stage1/提炼版/39-middleware.md) |
| 40-cors | [40_cors.py](stage1/40_cors.py) | [跨域 CORS](../docs/learning/stages/stage1/提炼版/40-cors.md) |
| 41-sql-databases | [41_sql_databases.py](stage1/41_sql_databases.py) | [SQL 数据库](../docs/learning/stages/stage1/提炼版/41-sql-databases.md) |
| 42-bigger-applications | [42_bigger_applications.py](stage1/42_bigger_applications.py) | [大型应用拆分 APIRouter](../docs/learning/stages/stage1/提炼版/42-bigger-applications.md) |
| 43-stream-json-lines | [43_stream_json_lines.py](stage1/43_stream_json_lines.py) | [流式 JSON Lines](../docs/learning/stages/stage1/提炼版/43-stream-json-lines.md) |
| 44-server-sent-events | [44_server_sent_events.py](stage1/44_server_sent_events.py) | [服务器推送事件 SSE](../docs/learning/stages/stage1/提炼版/44-server-sent-events.md) |
| 45-background-tasks | [45_background_tasks.py](stage1/45_background_tasks.py) | [后台任务](../docs/learning/stages/stage1/提炼版/45-background-tasks.md) |
| 46-metadata | [46_metadata.py](stage1/46_metadata.py) | [元数据与文档地址](../docs/learning/stages/stage1/提炼版/46-metadata.md) |
| 47-frontend | [47_frontend.py](stage1/47_frontend.py) | [前端集成](../docs/learning/stages/stage1/提炼版/47-frontend.md) |
| 48-static-files | [48_static_files.py](stage1/48_static_files.py) | [静态文件](../docs/learning/stages/stage1/提炼版/48-static-files.md) |
| 49-testing | [49_testing.py](stage1/49_testing.py) | [测试 TestClient](../docs/learning/stages/stage1/提炼版/49-testing.md) |
| 50-debugging | [50_debugging.py](stage1/50_debugging.py) | [调试](../docs/learning/stages/stage1/提炼版/50-debugging.md) |

## 阶段 2 示例

| 编号 | 示例 | 配套文档 |
|---|---|---|
| 00-advanced | [00_advanced.py](stage2/00_advanced.py) | [进阶总览](../docs/learning/stages/stage2/提炼版/00-advanced.md) |
| 01-stream-data | [01_stream_data.py](stage2/01_stream_data.py) | [流式数据](../docs/learning/stages/stage2/提炼版/01-stream-data.md) |
| 02-path-operation-advanced-configuration | [02_path_operation_advanced_configuration.py](stage2/02_path_operation_advanced_configuration.py) | [路径操作高级配置](../docs/learning/stages/stage2/提炼版/02-path-operation-advanced-configuration.md) |
| 03-additional-status-codes | [03_additional_status_codes.py](stage2/03_additional_status_codes.py) | [额外状态码](../docs/learning/stages/stage2/提炼版/03-additional-status-codes.md) |
| 04-response-directly | [04_response_directly.py](stage2/04_response_directly.py) | [直接返回响应](../docs/learning/stages/stage2/提炼版/04-response-directly.md) |
| 05-custom-response | [05_custom_response.py](stage2/05_custom_response.py) | [自定义响应](../docs/learning/stages/stage2/提炼版/05-custom-response.md) |
| 06-additional-responses | [06_additional_responses.py](stage2/06_additional_responses.py) | [额外响应定义](../docs/learning/stages/stage2/提炼版/06-additional-responses.md) |
| 07-response-cookies | [07_response_cookies.py](stage2/07_response_cookies.py) | [响应 Cookie](../docs/learning/stages/stage2/提炼版/07-response-cookies.md) |
| 08-response-headers | [08_response_headers.py](stage2/08_response_headers.py) | [响应头](../docs/learning/stages/stage2/提炼版/08-response-headers.md) |
| 09-response-change-status-code | [09_response_change_status_code.py](stage2/09_response_change_status_code.py) | [修改响应状态码](../docs/learning/stages/stage2/提炼版/09-response-change-status-code.md) |
| 10-advanced-dependencies | [10_advanced_dependencies.py](stage2/10_advanced_dependencies.py) | [高级依赖](../docs/learning/stages/stage2/提炼版/10-advanced-dependencies.md) |
| 11-security | [11_security.py](stage2/11_security.py) | [安全进阶](../docs/learning/stages/stage2/提炼版/11-security.md) |
| 12-security-oauth2-scopes | [12_security_oauth2_scopes.py](stage2/12_security_oauth2_scopes.py) | [OAuth2 作用域](../docs/learning/stages/stage2/提炼版/12-security-oauth2-scopes.md) |
| 13-security-http-basic-auth | [13_security_http_basic_auth.py](stage2/13_security_http_basic_auth.py) | [HTTP 基本认证](../docs/learning/stages/stage2/提炼版/13-security-http-basic-auth.md) |
| 14-using-request-directly | [14_using_request_directly.py](stage2/14_using_request_directly.py) | [直接使用 Request 对象](../docs/learning/stages/stage2/提炼版/14-using-request-directly.md) |
| 15-dataclasses | [15_dataclasses.py](stage2/15_dataclasses.py) | [dataclass 支持](../docs/learning/stages/stage2/提炼版/15-dataclasses.md) |
| 16-middleware | [16_middleware.py](stage2/16_middleware.py) | [中间件进阶](../docs/learning/stages/stage2/提炼版/16-middleware.md) |
| 17-sub-applications | [17_sub_applications.py](stage2/17_sub_applications.py) | [子应用挂载](../docs/learning/stages/stage2/提炼版/17-sub-applications.md) |
| 18-behind-a-proxy | [18_behind_a_proxy.py](stage2/18_behind_a_proxy.py) | [反向代理之后](../docs/learning/stages/stage2/提炼版/18-behind-a-proxy.md) |
| 19-templates | [19_templates.py](stage2/19_templates.py) | [模板引擎](../docs/learning/stages/stage2/提炼版/19-templates.md) |
| 20-websockets | [20_websockets.py](stage2/20_websockets.py) | [WebSockets](../docs/learning/stages/stage2/提炼版/20-websockets.md) |
| 21-lifespan | [21_lifespan.py](stage2/21_lifespan.py) | [生命周期事件 lifespan](../docs/learning/stages/stage2/提炼版/21-lifespan.md) |
| 22-opentelemetry | [22_opentelemetry.py](stage2/22_opentelemetry.py) | [OpenTelemetry 可观测性](../docs/learning/stages/stage2/提炼版/22-opentelemetry.md) |
| 23-testing-websockets | [23_testing_websockets.py](stage2/23_testing_websockets.py) | [测试 WebSockets](../docs/learning/stages/stage2/提炼版/23-testing-websockets.md) |
| 24-testing-lifespan | [24_testing_lifespan.py](stage2/24_testing_lifespan.py) | [测试 lifespan](../docs/learning/stages/stage2/提炼版/24-testing-lifespan.md) |
| 25-testing-dependencies | [25_testing_dependencies.py](stage2/25_testing_dependencies.py) | [测试依赖覆盖](../docs/learning/stages/stage2/提炼版/25-testing-dependencies.md) |
| 26-async-tests | [26_async_tests.py](stage2/26_async_tests.py) | [异步测试](../docs/learning/stages/stage2/提炼版/26-async-tests.md) |
| 27-settings | [27_settings.py](stage2/27_settings.py) | [配置与环境变量](../docs/learning/stages/stage2/提炼版/27-settings.md) |
| 28-openapi-callbacks | [28_openapi_callbacks.py](stage2/28_openapi_callbacks.py) | [OpenAPI 回调](../docs/learning/stages/stage2/提炼版/28-openapi-callbacks.md) |
| 29-openapi-webhooks | [29_openapi_webhooks.py](stage2/29_openapi_webhooks.py) | [OpenAPI Webhooks](../docs/learning/stages/stage2/提炼版/29-openapi-webhooks.md) |
| 30-wsgi | [30_wsgi.py](stage2/30_wsgi.py) | [WSGI 兼容](../docs/learning/stages/stage2/提炼版/30-wsgi.md) |
| 31-generate-clients | [31_generate_clients.py](stage2/31_generate_clients.py) | [生成客户端](../docs/learning/stages/stage2/提炼版/31-generate-clients.md) |
| 32-advanced-python-types | [32_advanced_python_types.py](stage2/32_advanced_python_types.py) | [高级 Python 类型](../docs/learning/stages/stage2/提炼版/32-advanced-python-types.md) |
| 33-json-base64-bytes | [33_json_base64_bytes.py](stage2/33_json_base64_bytes.py) | [JSON 中的 base64 字节](../docs/learning/stages/stage2/提炼版/33-json-base64-bytes.md) |
| 34-strict-content-type | [34_strict_content_type.py](stage2/34_strict_content_type.py) | [严格 Content-Type](../docs/learning/stages/stage2/提炼版/34-strict-content-type.md) |
| 35-request-body-limits | [35_request_body_limits.py](stage2/35_request_body_limits.py) | [请求体大小限制](../docs/learning/stages/stage2/提炼版/35-request-body-limits.md) |
| 36-fastapi-cli | [36_fastapi_cli.py](stage2/36_fastapi_cli.py) | [FastAPI CLI](../docs/learning/stages/stage2/提炼版/36-fastapi-cli.md) |
| 37-editor-support | [37_editor_support.py](stage2/37_editor_support.py) | [编辑器支持](../docs/learning/stages/stage2/提炼版/37-editor-support.md) |
| 38-ai-development | [38_ai_development.py](stage2/38_ai_development.py) | [AI 辅助开发](../docs/learning/stages/stage2/提炼版/38-ai-development.md) |

## 阶段 3 示例

| 编号 | 示例 | 配套文档 |
|---|---|---|
| 00-index | [00_index.py](stage3/00_index.py) | [部署总览](../docs/learning/stages/stage3/提炼版/00-index.md) |
| 01-versions | [01_versions.py](stage3/01_versions.py) | [版本管理](../docs/learning/stages/stage3/提炼版/01-versions.md) |
| 02-fastapicloud | [02_fastapicloud.py](stage3/02_fastapicloud.py) | [FastAPI Cloud](../docs/learning/stages/stage3/提炼版/02-fastapicloud.md) |
| 03-https | [03_https.py](stage3/03_https.py) | [HTTPS](../docs/learning/stages/stage3/提炼版/03-https.md) |
| 04-manually | [04_manually.py](stage3/04_manually.py) | [手动部署](../docs/learning/stages/stage3/提炼版/04-manually.md) |
| 05-concepts | [05_concepts.py](stage3/05_concepts.py) | [部署概念](../docs/learning/stages/stage3/提炼版/05-concepts.md) |
| 06-cloud | [06_cloud.py](stage3/06_cloud.py) | [云部署](../docs/learning/stages/stage3/提炼版/06-cloud.md) |
| 07-server-workers | [07_server_workers.py](stage3/07_server_workers.py) | [服务器与 Worker](../docs/learning/stages/stage3/提炼版/07-server-workers.md) |
| 08-docker | [08_docker.py](stage3/08_docker.py) | [Docker 部署](../docs/learning/stages/stage3/提炼版/08-docker.md) |

## 阶段 4 示例

| 编号 | 示例 | 配套文档 |
|---|---|---|
| 01-pytest | [01_pytest.py](stage4/01_pytest.py) | [pytest](../docs/learning/stages/stage4/提炼版/01-pytest.md) |
| 02-httpx | [02_httpx.py](stage4/02_httpx.py) | [httpx](../docs/learning/stages/stage4/提炼版/02-httpx.md) |
| 03-sqlite | [03_sqlite.py](stage4/03_sqlite.py) | [SQLite 与 SQL 基础](../docs/learning/stages/stage4/提炼版/03-sqlite.md) |
| 04-logging | [04_logging.py](stage4/04_logging.py) | [日志 logging](../docs/learning/stages/stage4/提炼版/04-logging.md) |
| 05-docker | [05_docker.py](stage4/05_docker.py) | [Docker 基础](../docs/learning/stages/stage4/提炼版/05-docker.md) |
| 06-llm-api | [06_llm_api.py](stage4/06_llm_api.py) | [LLM 接口](../docs/learning/stages/stage4/提炼版/06-llm-api.md) |
| 07-agent-loop | [07_agent_loop.py](stage4/07_agent_loop.py) | [Agent Loop 与工具注册](../docs/learning/stages/stage4/提炼版/07-agent-loop.md) |
| 08-evaluation | [08_evaluation.py](stage4/08_evaluation.py) | [评估方法](../docs/learning/stages/stage4/提炼版/08-evaluation.md) |
