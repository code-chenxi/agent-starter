# Agent Starter Quickstart

## Local Development

Agent Starter runs fully offline in mock mode. Start the API with Uvicorn and
install dependencies from `pyproject.toml`.

## Evaluation

The fixed evaluation suite contains 25 tasks. Run it with
`python -m app.evaluation` and inspect the generated JSON or Markdown report.

## Reliability

The agent validates model output with Pydantic, limits the number of steps,
and maps provider failures to stable error codes.

## Knowledge Retrieval

Markdown files are split into source-aware chunks and ranked with BM25. Answers
include citations only when relevant evidence is available.
