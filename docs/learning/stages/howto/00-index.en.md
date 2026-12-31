# General - How-To - Recipes

Learning index: [How-To 00-index](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/how-to/general/ (MIT license)

## Goals for This Section

- Be able to explain where the "Recipes" section sits in the official documentation: not the tutorial main thread, but a collection of topics to consult as needed;
- Be able to group the seven topics into three groups, and know what problem each topic solves and when it is actually needed;
- Know the prerequisites for reading this section: routes, dependencies, and response models from Stages 1 and 2 are already familiar.

Here are some links to other parts of the documentation to answer general or common questions.

## Data Filtering - Security { #data-filtering-security }

To make sure you don't return more data than needed, read the [Tutorial - Response Model - Return Type](https://fastapi.tiangolo.com/tutorial/response-model/) documentation.

## Optimize Response Performance - Response Model - Return Type { #optimize-response-performance-response-model-return-type }

To optimize performance when returning JSON data, use a return type or response model, so that Pydantic handles the serialization to JSON on the Rust side, without going through Python. For more, read the [Tutorial - Response Model - Return Type](https://fastapi.tiangolo.com/tutorial/response-model/) documentation.

To add tags and grouping for **path operations** in the documentation interface, read the [Tutorial - Path Operation Configuration - Tags](https://fastapi.tiangolo.com/tutorial/path-operation-configuration/#tags) documentation.

## Docs Summary and Description - OpenAPI { #docs-summary-and-description-openapi }

To add a summary and description for **path operations** in the documentation interface, read the [Tutorial - Path Operation Configuration - Summary and Description](https://fastapi.tiangolo.com/tutorial/path-operation-configuration/#summary-and-description) documentation.

## Docs Response Description - OpenAPI { #docs-response-description-openapi }

To define and display response descriptions in the documentation interface, read the [Tutorial - Path Operation Configuration - Response Description](https://fastapi.tiangolo.com/tutorial/path-operation-configuration/#response-description) documentation.

## Docs Deprecate **Path Operation** - OpenAPI { #docs-deprecate-path-operation-openapi }

To display deprecated **path operations** in the documentation interface, read the [Tutorial - Path Operation Configuration - Deprecate](https://fastapi.tiangolo.com/tutorial/path-operation-configuration/#deprecate-a-path-operation) documentation.

## Convert Any Data to JSON-Compatible Format { #convert-any-data-to-json-compatible-format }

To convert any data to a JSON-compatible format, read the [Tutorial - JSON Compatible Encoder](https://fastapi.tiangolo.com/tutorial/encoder/) documentation.

To add OpenAPI metadata, including license, version, contact information, etc., read the [Tutorial - Metadata and Docs URLs](https://fastapi.tiangolo.com/tutorial/metadata/) documentation.

## OpenAPI Custom URL { #openapi-custom-url }

To customize the OpenAPI URL (or remove it), read the [Tutorial - Metadata and Docs URLs](https://fastapi.tiangolo.com/tutorial/metadata/#openapi-url) documentation.

## OpenAPI Docs URL { #openapi-docs-url }

To change the URL used by the automatically generated documentation user interface, read the [Tutorial - Metadata and Docs URLs](https://fastapi.tiangolo.com/tutorial/metadata/#docs-urls).
