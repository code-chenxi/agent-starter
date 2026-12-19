# Operations Guide

## Local run

Start the local API with Uvicorn and the app entry point. Tests run offline
without a real provider key.

## Evaluation runner

The fixed Agent evaluation suite contains 25 tasks. Evaluation cost is
calculated from prompt token usage and completion token usage using
configurable per-million-token prices.

## Database files

The SQLite database uses WAL journal mode and foreign key enforcement. Its
default file is data/agent.db, and deployments persist that directory in a
volume.

## Docker deployment

The container runs as a non-root user, exposes the API port, and checks the
health endpoint. Configuration is supplied through environment variables.
