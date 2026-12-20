"""OpenAPI documentation completeness and accuracy.

The generated schema must describe the API as it actually
behaves: every operation summarized/described/tagged, error
responses in the uniform envelope shape the handlers return
(not FastAPI's auto-generated ``HTTPValidationError``), and the
optional bearer-token gate declared as a security scheme
exactly when a token is configured.  Documentation only --
runtime auth/routing behavior is pinned unchanged here too.
"""

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.openapi import ErrorResponse, ValidationErrorResponse
from app.main import create_app

API_TOKEN = "openapi-docs-test-token"
AUTH = {"Authorization": f"Bearer {API_TOKEN}"}

EXPECTED_OPERATIONS = {
    ("get", "/health"),
    ("get", "/ready"),
    ("get", "/metrics"),
    ("get", "/tools"),
    ("post", "/conversations"),
    ("get", "/conversations"),
    ("get", "/conversations/{conversation_id}"),
    ("get", "/conversations/{conversation_id}/export"),
    ("patch", "/conversations/{conversation_id}"),
    ("delete", "/conversations/{conversation_id}"),
    ("post", "/agent"),
    ("post", "/agent/stream"),
    ("get", "/knowledge/status"),
    ("post", "/knowledge/query"),
    ("get", "/tasks"),
    ("get", "/tasks/{task_id}"),
    ("get", "/tasks/{task_id}/trace"),
    ("get", "/approvals"),
    ("get", "/approvals/{approval_id}"),
    ("post", "/approvals/{approval_id}/approve"),
    ("post", "/approvals/{approval_id}/reject"),
}


def make_app(tmp_path, **settings_overrides):
    return create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
            **settings_overrides,
        )
    )


def operations(spec):
    return {
        (method, path): operation
        for path, methods in spec["paths"].items()
        for method, operation in methods.items()
    }


def fetch_spec(tmp_path, **settings_overrides):
    headers = AUTH if settings_overrides.get("api_token") else {}
    with TestClient(make_app(tmp_path, **settings_overrides)) as client:
        response = client.get("/openapi.json", headers=headers)
    assert response.status_code == 200
    return response.json()


def test_every_operation_documented_and_tagged(tmp_path):
    spec = fetch_spec(tmp_path)

    assert spec["info"]["title"] == "Agent Starter"
    assert spec["info"]["description"]
    declared_tags = {tag["name"] for tag in spec["tags"]}
    assert declared_tags == {
        "operations",
        "agent",
        "conversations",
        "knowledge",
        "tasks",
        "approvals",
        "tools",
    }
    for tag in spec["tags"]:
        assert tag["description"]

    ops = operations(spec)
    assert set(ops) == EXPECTED_OPERATIONS
    for (method, path), operation in ops.items():
        assert operation["summary"], (method, path)
        assert operation["description"], (method, path)
        assert len(operation["tags"]) == 1, (method, path)
        assert operation["tags"][0] in declared_tags
        for parameter in operation.get("parameters", []):
            assert parameter.get("description"), (
                method,
                path,
                parameter["name"],
            )


def test_request_body_fields_documented(tmp_path):
    spec = fetch_spec(tmp_path)
    schemas = spec["components"]["schemas"]
    for model in (
        "AgentRequest",
        "ConversationCreate",
        "ConversationRename",
        "KnowledgeQueryRequest",
    ):
        for field, schema in schemas[model]["properties"].items():
            assert schema.get("description"), (model, field)


def test_error_schemas_match_uniform_envelope(tmp_path):
    spec = fetch_spec(tmp_path)
    schemas = spec["components"]["schemas"]

    # FastAPI's auto-generated shapes are never returned on
    # the wire and must not be documented.
    assert "HTTPValidationError" not in schemas
    assert "ValidationError" not in schemas

    assert set(schemas["ErrorDetail"]["properties"]) == {
        "code",
        "message",
        "request_id",
    }
    assert schemas["ErrorResponse"]["properties"]["error"] == {
        "$ref": "#/components/schemas/ErrorDetail"
    }
    validation_detail = schemas["ValidationErrorDetail"]
    assert "details" in validation_detail["properties"]
    assert "NotReadyResponse" in schemas


def test_error_responses_declared_per_operation(tmp_path):
    spec = fetch_spec(tmp_path)
    ops = operations(spec)

    def statuses(method, path):
        return set(ops[(method, path)]["responses"])

    def schema_ref(method, path, status):
        content = ops[(method, path)]["responses"][status][
            "content"
        ]["application/json"]["schema"]
        return content.get("$ref", "")

    # Health is public and quota-exempt: no 401/429 documented.
    assert statuses("get", "/health") == {"200", "500"}
    # Every protected operation documents the conditional
    # middleware rejections and the generic 500, in the
    # uniform envelope model.
    for (method, path), operation in ops.items():
        if path == "/health":
            continue
        assert {"401", "429", "500"} <= set(
            operation["responses"]
        ), (method, path)
        assert schema_ref(method, path, "401").endswith(
            "/ErrorResponse"
        )

    # Domain statuses reflect what each handler can return.
    assert {"404", "409", "413", "422", "502", "503", "504"} <= (
        statuses("post", "/agent")
    )
    agent_422 = ops[("post", "/agent")]["responses"]["422"][
        "content"
    ]["application/json"]["schema"]["oneOf"]
    assert {entry["$ref"] for entry in agent_422} == {
        "#/components/schemas/ValidationErrorResponse",
        "#/components/schemas/ErrorResponse",
    }
    assert schema_ref("get", "/ready", "503").endswith(
        "/NotReadyResponse"
    )
    assert "409" in statuses(
        "delete", "/conversations/{conversation_id}"
    )
    assert "409" in statuses("post", "/knowledge/query")
    assert "404" in statuses("get", "/tasks/{task_id}")
    assert "404" in statuses(
        "post", "/approvals/{approval_id}/approve"
    )
    # Path-parameter-only operations declare no phantom 422.
    assert "422" not in statuses("get", "/tasks/{task_id}")
    assert "422" not in statuses(
        "post", "/approvals/{approval_id}/reject"
    )
    # Body endpoints document the size limit; bodyless do not.
    assert "413" in statuses("post", "/conversations")
    assert "413" not in statuses("get", "/conversations")

    # Success-shape documentation for the special responses.
    stream_200 = ops[("post", "/agent/stream")]["responses"][
        "200"
    ]
    assert "text/event-stream" in stream_200["content"]
    export_200 = ops[
        ("get", "/conversations/{conversation_id}/export")
    ]["responses"]["200"]
    assert "attachment" in export_200["description"]
    assert "201" in statuses("post", "/conversations")


def test_live_error_bodies_validate_against_documented_models(
    tmp_path,
):
    with TestClient(make_app(tmp_path)) as client:
        not_found = client.get("/conversations/missing")
        invalid = client.post("/agent", json={"text": "  "})

    assert not_found.status_code == 404
    parsed = ErrorResponse.model_validate(not_found.json())
    assert parsed.error.code == "CONVERSATION_NOT_FOUND"
    assert parsed.error.request_id

    assert invalid.status_code == 422
    parsed = ValidationErrorResponse.model_validate(
        invalid.json()
    )
    assert parsed.error.code == "VALIDATION_ERROR"
    assert parsed.error.details[0].location == "body.text"


def test_security_scheme_declared_only_with_token(tmp_path):
    spec = fetch_spec(tmp_path, api_token=API_TOKEN)

    scheme = spec["components"]["securitySchemes"]["ApiToken"]
    assert scheme["type"] == "http"
    assert scheme["scheme"] == "bearer"
    assert scheme["description"]

    for (method, path), operation in operations(spec).items():
        if path == "/health":
            assert operation["security"] == []
        else:
            assert operation["security"] == [{"ApiToken": []}], (
                method,
                path,
            )


def test_no_security_declared_without_token(tmp_path):
    spec = fetch_spec(tmp_path)

    assert "securitySchemes" not in spec.get("components", {})
    for operation in operations(spec).values():
        assert "security" not in operation


def test_docs_usable_and_runtime_auth_unchanged(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        docs = client.get("/docs")
        assert docs.status_code == 200
        assert "swagger" in docs.text.lower()
        assert client.get("/openapi.json").status_code == 200

    with TestClient(
        make_app(tmp_path, api_token=API_TOKEN)
    ) as client:
        # Declaring the scheme changed no runtime decision:
        # health stays public, docs/schema stay gated, and
        # the token opens them (Swagger UI Authorize sends
        # exactly this header for Try-it-out).
        assert client.get("/health").status_code == 200
        assert client.get("/docs").status_code == 401
        assert client.get("/openapi.json").status_code == 401
        assert client.get("/docs", headers=AUTH).status_code == 200
        spec_response = client.get("/openapi.json", headers=AUTH)
        assert spec_response.status_code == 200
        unauthorized = client.get("/tools")
        assert unauthorized.status_code == 401
        parsed = ErrorResponse.model_validate(
            unauthorized.json()
        )
        assert parsed.error.code == "UNAUTHORIZED"
        assert client.get("/tools", headers=AUTH).status_code == 200
