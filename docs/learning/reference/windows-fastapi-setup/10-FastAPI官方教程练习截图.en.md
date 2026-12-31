# FastAPI Official Tutorial Practice Screenshots

Week 1 prerequisite study record: hands-on screenshots from completing the First Steps and Path Parameters exercises following the FastAPI official tutorial.

## First Steps: The First Endpoint and Automatic Documentation

Starting the development server, which automatically discovers the entrypoint `main:app`:

![Starting the development server](../images/guides-02-firststeps-01-启动开发服务器.png)

Visiting the root path, which returns JSON:

![Root path JSON response](../images/guides-02-firststeps-02-根路径JSON响应.png)

Swagger UI interactive documentation (`/docs`):

![Swagger UI documentation page](../images/guides-02-firststeps-03-SwaggerUI文档页.png)

![Swagger endpoint details](../images/guides-02-firststeps-04-Swagger接口详情.png)

ReDoc documentation (`/redoc`):

![ReDoc documentation page](../images/guides-02-firststeps-05-ReDoc文档页.png)

The raw OpenAPI specification (`/openapi.json`), from which the documentation pages are generated:

![OpenAPI specification JSON](../images/guides-02-firststeps-06-OpenAPI规范JSON.png)

## Path Parameters

How path parameters are presented in Swagger UI, including types and the 422 validation error description:

![Swagger UI path parameters](../images/guides-03-pathparams-01-SwaggerUI路径参数.png)

![ReDoc path parameters](../images/guides-03-pathparams-02-ReDoc路径参数.png)

Enum-typed path parameters are presented as a dropdown in the documentation page:

![Enum parameter dropdown selection](../images/guides-03-pathparams-03-枚举参数下拉选择.png)
