# How-To - Recipes

This section corresponds to the How-To Recipes in the official FastAPI documentation, placed after Deployment (Deployment) and before Companion Knowledge (Companion Knowledge). It is not a main thread that must be read from start to finish, but seven topics to consult "when you run into a specific problem": model migration, GraphQL, custom route classes, and four customization techniques around OpenAPI and the documentation UI.

Follow the checklist numbering for the learning order, and tick items off in the workbench / mind map. Each topic has one learning document, with example code under the same number in `ai-lab/howto/` at the repository root, simulated with the pure standard library and runnable directly.

Verify against the official FastAPI website https://fastapi.tiangolo.com; each article notes the corresponding official link (MIT license), and the body text is copied verbatim from the official Chinese version (MIT license), only applying this repository's rendering style.

- [00-index General Overview](00-index.en.md)
- [01-pydantic-v2-migration Migrate from Pydantic v1 to Pydantic v2](01-pydantic-v2-migration.en.md)
- [02-graphql GraphQL](02-graphql.en.md)
- [03-custom-request-and-route Custom Request and APIRoute Class](03-custom-request-and-route.en.md)
- [04-conditional-openapi Configure OpenAPI Conditionally](04-conditional-openapi.en.md)
- [05-extending-openapi Extending OpenAPI](05-extending-openapi.en.md)
- [06-separate-openapi-schemas Separate Input and Output Schemas](06-separate-openapi-schemas.en.md)
- [07-custom-docs-ui-assets Self-Host Custom Documentation UI Static Assets](07-custom-docs-ui-assets.en.md)

## How to Study

First read the 00 overview to build a map; read 01 closely only when taking over an old project; for 02, first decide whether you actually want GraphQL before getting started; 03 is good material for understanding the framework's internal mechanisms; 04–07 form a set and are best read in sequence — after finishing them, you will be able to independently control the on/off switch, appearance, and offline availability of `/docs`.
