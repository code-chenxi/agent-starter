# 05 Pydantic Basics

> Reference source: the official Pydantic documentation (v2) on models, fields, and validation; companion code: `companion-lab/05-pydantic/main.py` (needs an environment with pydantic installed). This text is originally worded, borrowing only the conceptual framework and copying no original text.

## Lesson goals

- Define data structures with BaseModel and understand "construction is validation";
- Add constraints to fields with Field;
- Master the two conversion directions, model_validate / model_dump;
- Read the structure of validation errors and locate which field has what problem.

## BaseModel: annotations as specification

```python
from pydantic import BaseModel, Field

class User(BaseModel):
    name: str
    age: int = Field(default=0, ge=0)
    tags: list[str] = []
    note: str | None = None

user = User(name="ada", age="28")   # "28" auto-converts to 28
print(user.age, type(user.age))     # 28 <class 'int'>
User(name="ada", age="abc")         # ValidationError
User(age=3)                        # ValidationError, missing name
```

**Define the structure with type annotations; construction validates and converts automatically.** What can be converted is converted (a numeric string to int); what cannot raises ValidationError, with structured error information: which field, what problem, what the input was.

## Field constraints

`Field` adds constraints beyond the type, and violating them likewise raises ValidationError:

- Numeric ranges: `ge`/`le` (greater/less than or equal), `gt`/`lt` (strictly greater/less);
- Length: `min_length`/`max_length`, for strings and lists alike — e.g. `Field(min_length=1)` blocks empty strings;
- Format: `pattern` regex, e.g. phone numbers or ID formats;
- Others: `default` value, `description` (which goes into the API docs).

Note that a mutable default like `tags: list[str] = []` is a pitfall in plain functions but fine in Pydantic — it copies one per instance. Required fields have no default and must be passed; fields with defaults may be omitted.

## Nesting and lists

```python
class ToolCall(BaseModel):
    tool: str
    args: dict = {}

class AgentRequest(BaseModel):
    text: str
    calls: list[ToolCall] = []
```

When a field is another BaseModel, a dict passed in is recursively validated into an object. After model-output JSON is parsed into a dict, one step completes structural validation — exactly how the project validates model output.

## Validating and exporting

Each direction has a pair of methods:

- **In**: construct directly with `User(name=..., age=...)`; with an existing dict use `User.model_validate(data)` (equivalent to `User(**data)`, but with clearer semantics); with a JSON string use `User.model_validate_json(s)`, parsing and validating in one step.
- **Out**: `model_dump()` to a plain dict, `model_dump_json()` to a JSON string, `model_dump(exclude_none=True)` to drop None fields. Storing to a database, sending requests, and writing logs all rely on exporting.

## Validation error structure

ValidationError is not a one-sentence error; `e.errors()` returns a structured list where each error is a dict:

```python
try:
    User(name="ada", age=-1)
except ValidationError as e:
    print(e.errors())
    # [{'type': 'greater_than_equal', 'loc': ('age',),
    #   'msg': 'Input should be greater than or equal to 0', 'input': -1, ...}]
```

Key fields: `loc` is the error location (a path tuple when nested, e.g. `('calls', 0, 'tool')`), `msg` is the human-readable explanation, `type` is the error category, and `input` is the value actually passed. FastAPI's 422 response body puts this structure into `detail`; when troubleshooting, look at loc first to locate the field, then msg.

## Validators (advanced preview)

`@field_validator` customizes single-field validation/cleaning, such as stripping then checking for emptiness; `@model_validator` does cross-field validation. The project's week-1 blocking of whitespace-only input is this kind of logic. Know the layer exists for now; expand when you write it.

## Difference from plain classes

Plain class annotations are not enforced (checklist 0.2); BaseModel truly validates at construction. The cost is performance overhead and strictness: extra unknown fields are ignored by default and can be configured to be forbidden. Use BaseModel at external data entry points; for internal trusted data, plain classes/dataclasses are enough.

## Hands-on exercises

1. Run `companion-lab/05-pydantic/main.py` and look at the error structure printed when a constraint is violated;
2. Add a `Field(pattern=...)` constraint to the example User, or cap age at le=150, and deliberately pass a wrong value to see the error;
3. Convert a dict into a model with model_validate, then export it back with model_dump(exclude_none=True) and compare the differences.

## Common pitfalls

- Thinking writing type annotations gives you validation — plain classes do not validate; only BaseModel construction truly does;
- Passing extra unknown fields and expecting an error — by default they are ignored, so a misspelled field name silently vanishes; configure forbidding when needed;
- Returning ValidationError as a 500 server fault — it is a client data problem and should map to 422;
- Printing only str(e) on validation failure, a muddled blob — use e.errors() to see loc and msg when troubleshooting.

## Project cross-reference

AgentRequest.text required and non-empty, ToolCall.tool nullable, args a dict — all defined with BaseModel. FastAPI receives request JSON and automatically validates it into a model object, returning 422 + detail on failure; your route function always receives valid data.

## Summary

Pydantic turns type annotations into an executable specification: construction validates and converts, Field adds constraints, model_validate goes in and model_dump comes out, and errors are structured and locatable. Guard external data entry points with it; internal trusted data does not need it.

## Chapter self-check

1. What is the fundamental difference between Pydantic and plain class annotations?
2. What happens when a dict is passed to a nested model?
3. What happens when a Field ge constraint is violated?
4. How do model_validate and direct construction `User(**data)` relate?
5. In a validation error, what are loc, msg, and input?

<details><summary>Answers</summary>

1. BaseModel truly validates and converts at construction; plain classes do not enforce.
2. It is recursively validated into sub-model objects.
3. ValidationError is raised, pointing out the field and the constraint.
4. They are equivalent — both construct from a dict with validation; model_validate has clearer semantics, and JSON strings use model_validate_json.
5. loc is the error field path, msg the error explanation, input the value actually passed.

</details>
