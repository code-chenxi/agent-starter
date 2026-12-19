import json

import pytest
from pydantic import ValidationError

from app.evaluation import (
    EvaluationDataset,
    EvaluationDatasetError,
    load_evaluation_dataset,
)


def test_fixed_dataset_has_unique_tasks_and_full_category_coverage():
    dataset = load_evaluation_dataset()

    assert dataset.version == 1
    assert len(dataset.tasks) == 25
    assert len({task.id for task in dataset.tasks}) == len(dataset.tasks)
    assert {task.category for task in dataset.tasks} == {
        "simple",
        "tool_selection",
        "multi_step",
        "approval",
        "anomalous",
        "failure",
    }
    assert all(
        task.expected.error_code
        for task in dataset.tasks
        if task.expected.status == "error"
    )


def test_duplicate_task_ids_are_rejected():
    payload = json.loads(
        load_evaluation_dataset().model_dump_json()
    )
    payload["tasks"][1]["id"] = payload["tasks"][0]["id"]

    with pytest.raises(ValidationError, match="unique"):
        EvaluationDataset.model_validate(payload)


def test_invalid_loader_input_has_stable_error(tmp_path):
    invalid_json = tmp_path / "tasks.json"
    invalid_json.write_text("{not-json", encoding="utf-8")

    with pytest.raises(EvaluationDatasetError, match="cannot load"):
        load_evaluation_dataset(invalid_json)


def test_error_expectation_requires_error_code(tmp_path):
    payload = json.loads(
        load_evaluation_dataset().model_dump_json()
    )
    payload["tasks"][0]["expected"] = {"status": "error"}
    invalid = tmp_path / "tasks.json"
    invalid.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(EvaluationDatasetError, match="invalid"):
        load_evaluation_dataset(invalid)
