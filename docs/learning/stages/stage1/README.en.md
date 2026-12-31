# Stage 1 FastAPI Learning: Study Plan

All of Stage 1 is in this one plan; study in the order below: the three prerequisite articles → features and basic concepts → Tutorial - User Guide → Advanced User Guide → CLI / editor / AI development → deployment → recipes. Tick items off based on passing a self-test, in the workbench/mind map. Verify against the official FastAPI website https://fastapi.tiangolo.com; each article notes its corresponding official link. Example code is in `ai-lab/` at the repository root (the tutorial / advanced / deploy / howto groups correspond to the groups below), one directory per section with entry point `main.py`, numbered to match the documents.

## 0. The Three Prerequisite Articles (companion knowledge miscellany, read first)

Stage 1 makes heavy use of decorators, Pydantic models, and async, so fill in these three articles before formally starting; read them, then move on, and look back at the relevant article when you hit unfamiliar syntax.

<details class="fold-list" open>
<summary>Checklist for this group (3 items)</summary>

- [02 How Decorators Work](../misc/02-decorators.en.md): where the `@app.get` and `@field_validator` of routes and dependencies come from. Acceptance: be able to explain that a decorator is "receives a function, returns a new function" and `@` is just syntactic sugar.
- [07 Pydantic Basics](../misc/07-pydantic.en.md): the validation mechanism of request/response models. Acceptance: be able to explain why `BaseModel` doesn't require writing validation code yourself.
- [04 async/await and the Event Loop](../misc/04-async.en.md): `async def` routes and the concurrency model. Acceptance: be able to distinguish synchronous/asynchronous waiting and know that a coroutine object must be `await`ed to run.

</details>

## 1. Features and Basic Concepts

First build a global impression, then fill in two concepts that run through the whole stage.

<details class="fold-list">
<summary>Checklist for this group (3 items)</summary>

- [FastAPI Features](00-features.en.md): an overview of the framework's selling points, knowing what each later part solves. Acceptance: be able to recount how type hints, dependency injection, and automatic docs relate.
- [A Brief Introduction to Python Type Hints](00-python-types.en.md): annotations are written for the editor and FastAPI. Acceptance: be able to read `str | None` and `list[...]` and add annotations to functions.
- [Concurrency async / await](00-async.en.md): the concurrency model from FastAPI's perspective. Acceptance: be able to judge whether a route should use `async def` or `def`.

</details>

## 2. Tutorial - User Guide

The main thread. Advance by number: first requests in and out (parameters, request body, responses), then dependency injection and security, and finally middleware, databases, bigger applications, streaming, and testing. Examples are in `ai-lab/tutorial/`.

<details class="fold-list">
<summary>Checklist for this group (51 items)</summary>

- [00-tutorial Tutorial - User Guide](00-tutorial.en.md)
- [01-first-steps First Steps: Creating the App and the First Endpoint](01-first-steps.en.md)
- [02-path-params Path Parameters](02-path-params.en.md)
- [03-query-params Query Parameters](03-query-params.en.md)
- [04-body Request Body](04-body.en.md)
- [05-query-params-str-validations Query Parameters and String Validations](05-query-params-str-validations.en.md)
- [06-path-params-numeric-validations Path Parameters and Numeric Validations](06-path-params-numeric-validations.en.md)
- [07-query-param-models Query Parameter Models](07-query-param-models.en.md)
- [08-body-multiple-params Body - Multiple Parameters](08-body-multiple-params.en.md)
- [09-body-fields Body - Fields](09-body-fields.en.md)
- [10-body-nested-models Nested Models](10-body-nested-models.en.md)
- [11-schema-extra-example Schema Extra Example Data](11-schema-extra-example.en.md)
- [12-extra-data-types Extra Data Types](12-extra-data-types.en.md)
- [13-cookie-params Cookie Parameters](13-cookie-params.en.md)
- [14-header-params Header Parameters](14-header-params.en.md)
- [15-cookie-param-models Cookie Parameter Models](15-cookie-param-models.en.md)
- [16-header-param-models Header Parameter Models](16-header-param-models.en.md)
- [17-response-model Response Model](17-response-model.en.md)
- [18-extra-models Extra Models](18-extra-models.en.md)
- [19-response-status-code Response Status Code](19-response-status-code.en.md)
- [20-request-forms Request Forms](20-request-forms.en.md)
- [21-request-form-models Request Form Models](21-request-form-models.en.md)
- [22-request-files Request Files](22-request-files.en.md)
- [23-request-forms-and-files Request Forms and Files](23-request-forms-and-files.en.md)
- [24-handling-errors Handling Errors](24-handling-errors.en.md)
- [25-path-operation-configuration Path Operation Configuration](25-path-operation-configuration.en.md)
- [26-encoder JSON Compatible Encoder `jsonable_encoder`](26-encoder.en.md)
- [27-body-updates Body - Updates with PUT/PATCH](27-body-updates.en.md)
- [28-dependencies Dependencies - First Steps](28-dependencies.en.md)
- [29-dependencies-classes-as-dependencies Classes as Dependencies](29-dependencies-classes-as-dependencies.en.md)
- [30-dependencies-sub-dependencies Sub-dependencies](30-dependencies-sub-dependencies.en.md)
- [31-dependencies-dependencies-in-path-operation-decorators Dependencies in Path Operation Decorators](31-dependencies-dependencies-in-path-operation-decorators.en.md)
- [32-dependencies-global-dependencies Global Dependencies](32-dependencies-global-dependencies.en.md)
- [33-dependencies-dependencies-with-yield Dependencies with `yield` (resource cleanup)](33-dependencies-dependencies-with-yield.en.md)
- [34-security Security Overview](34-security.en.md)
- [35-security-first-steps Security - First Steps, OAuth2 Password Flow](35-security-first-steps.en.md)
- [36-security-get-current-user Get Current User](36-security-get-current-user.en.md)
- [37-security-simple-oauth2 Simple OAuth2](37-security-simple-oauth2.en.md)
- [38-security-oauth2-jwt OAuth2 and JWT](38-security-oauth2-jwt.en.md)
- [39-middleware Middleware](39-middleware.en.md)
- [40-cors CORS](40-cors.en.md)
- [41-sql-databases SQL Databases](41-sql-databases.en.md)
- [42-bigger-applications Bigger Applications, Splitting with APIRouter](42-bigger-applications.en.md)
- [43-stream-json-lines Stream JSON Lines](43-stream-json-lines.en.md)
- [44-server-sent-events Server-Sent Events SSE](44-server-sent-events.en.md)
- [45-background-tasks Background Tasks](45-background-tasks.en.md)
- [46-metadata Metadata and Docs URLs](46-metadata.en.md)
- [47-frontend Frontend Integration](47-frontend.en.md)
- [48-static-files Static Files](48-static-files.en.md)
- [49-testing Testing with TestClient](49-testing.en.md)
- [50-debugging Debugging](50-debugging.en.md)

</details>

Acceptance: be able to write a complete endpoint from scratch with validation, dependency injection, JWT login, and tests, and explain the role of each decorator and parameter declaration.

## 3. Advanced User Guide

A deepening of the tutorial: response details, advanced dependencies and security, WebSockets, lifespan, advanced testing, settings, and advanced OpenAPI. Examples are in `ai-lab/advanced/`; advance by number, and study the ⭐ items deeply.

<details class="fold-list">
<summary>Checklist for this group (39 items)</summary>

- [00-advanced Advanced Overview](../stage2/00-advanced.en.md)
- [01-stream-data Stream Data](../stage2/01-stream-data.en.md)
- [02-path-operation-advanced-configuration Path Operation Advanced Configuration](../stage2/02-path-operation-advanced-configuration.en.md)
- [03-additional-status-codes Additional Status Codes](../stage2/03-additional-status-codes.en.md)
- [04-response-directly Return a Response Directly](../stage2/04-response-directly.en.md)
- [05-custom-response Custom Response](../stage2/05-custom-response.en.md)
- [06-additional-responses Additional Responses](../stage2/06-additional-responses.en.md)
- [07-response-cookies Response Cookies](../stage2/07-response-cookies.en.md)
- [08-response-headers Response Headers](../stage2/08-response-headers.en.md)
- [09-response-change-status-code Change Response Status Code](../stage2/09-response-change-status-code.en.md)
- [10-advanced-dependencies Advanced Dependencies](../stage2/10-advanced-dependencies.en.md)
- [11-security Advanced Security](../stage2/11-security.en.md)
- [12-security-oauth2-scopes OAuth2 Scopes](../stage2/12-security-oauth2-scopes.en.md)
- [13-security-http-basic-auth HTTP Basic Auth](../stage2/13-security-http-basic-auth.en.md)
- [14-using-request-directly Using the Request Object Directly](../stage2/14-using-request-directly.en.md)
- [15-dataclasses Dataclasses Support](../stage2/15-dataclasses.en.md)
- [16-middleware Advanced Middleware](../stage2/16-middleware.en.md)
- [17-sub-applications Sub-Applications - Mounts](../stage2/17-sub-applications.en.md)
- [18-behind-a-proxy Behind a Proxy](../stage2/18-behind-a-proxy.en.md)
- [19-templates Templates](../stage2/19-templates.en.md)
- [20-websockets WebSockets](../stage2/20-websockets.en.md)
- [21-lifespan Lifespan Events](../stage2/21-lifespan.en.md)
- [22-opentelemetry OpenTelemetry Observability](../stage2/22-opentelemetry.en.md)
- [23-testing-websockets Testing WebSockets](../stage2/23-testing-websockets.en.md)
- [24-testing-lifespan Testing Lifespan](../stage2/24-testing-lifespan.en.md)
- [25-testing-dependencies Testing Dependencies - Overrides](../stage2/25-testing-dependencies.en.md)
- [26-async-tests Async Tests](../stage2/26-async-tests.en.md)
- [27-settings Settings and Environment Variables](../stage2/27-settings.en.md)
- [28-openapi-callbacks OpenAPI Callbacks](../stage2/28-openapi-callbacks.en.md)
- [29-openapi-webhooks OpenAPI Webhooks](../stage2/29-openapi-webhooks.en.md)
- [30-wsgi WSGI Compatibility](../stage2/30-wsgi.en.md)
- [31-generate-clients Generate Clients](../stage2/31-generate-clients.en.md)
- [32-advanced-python-types Advanced Python Types](../stage2/32-advanced-python-types.en.md)
- [33-json-base64-bytes Base64 Bytes in JSON](../stage2/33-json-base64-bytes.en.md)
- [34-strict-content-type Strict Content-Type](../stage2/34-strict-content-type.en.md)
- [35-request-body-limits Request Body Size Limits](../stage2/35-request-body-limits.en.md)
- [36-fastapi-cli FastAPI CLI](../stage2/36-fastapi-cli.en.md)
- [37-editor-support Editor Support](../stage2/37-editor-support.en.md)
- [38-ai-development Developing with AI](../stage2/38-ai-development.en.md)

</details>

Acceptance: be able to handle custom responses, scope permissions, WebSockets, and lifespan, and write override tests for dependencies.

## 4. CLI, Editor Support, and Developing with AI

Three toolchain articles; skim through them after finishing the advanced guide, and use them every day in development.

<details class="fold-list">
<summary>Checklist for this group (3 items)</summary>

- [FastAPI CLI](../stage2/36-fastapi-cli.en.md): the relationship between `fastapi dev/run` and uvicorn. Acceptance: be able to start the service with the CLI and explain the entry point convention.
- [Editor Support](../stage2/37-editor-support.en.md): type checking and completion configuration. Acceptance: be able to jump to definitions and get type errors reported in the editor.
- [Developing with AI](../stage2/38-ai-development.en.md): the official skill and how to collaborate with AI. Acceptance: know that the skill updates with versions and how to enable it.

</details>

## 5. Deployment

Sending the application online: versions, HTTPS, cloud and manual deployment, workers, Docker. Examples are in `ai-lab/deploy/`.

<details class="fold-list">
<summary>Checklist for this group (9 items)</summary>

- [Deployment Overview](../stage3/00-index.en.md)
- [Version Management](../stage3/01-versions.en.md)
- [FastAPI Cloud](../stage3/02-fastapicloud.en.md)
- [HTTPS](../stage3/03-https.en.md)
- [Manual Deployment](../stage3/04-manually.en.md)
- [Deployment Concepts](../stage3/05-concepts.en.md)
- [Cloud Deployment](../stage3/06-cloud.en.md)
- [Server and Workers](../stage3/07-server-workers.en.md)
- [Docker Deployment](../stage3/08-docker.en.md)

</details>

Acceptance: be able to choose a way to deploy and explain what HTTPS, the number of workers, and containers each solve.

## 6. How-To - Recipes

Recipes to consult as needed: Pydantic migration, GraphQL, custom routing, OpenAPI customization, self-hosting the docs UI. Examples are in `ai-lab/howto/`; no need to study them in order — come back and look them up when you hit the corresponding problem.

<details class="fold-list">
<summary>Checklist for this group (8 items)</summary>

- [General - How-To - Recipes](../howto/00-index.en.md)
- [Migrating from Pydantic v1 to Pydantic v2](../howto/01-pydantic-v2-migration.en.md)
- [GraphQL](../howto/02-graphql.en.md)
- [Custom Request and APIRoute Classes](../howto/03-custom-request-and-route.en.md)
- [Configure OpenAPI Conditionally](../howto/04-conditional-openapi.en.md)
- [Extending OpenAPI](../howto/05-extending-openapi.en.md)
- [Whether to Generate Separate OpenAPI JSON Schemas for Input and Output](../howto/06-separate-openapi-schemas.en.md)
- [Self-Hosting Custom Docs UI Static Assets](../howto/07-custom-docs-ui-assets.en.md)

</details>

Acceptance: be able to judge which recipe your problem belongs to and adapt it accordingly.
