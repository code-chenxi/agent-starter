"""Evaluation dataset loading is bounded and strict.

The runner executes an agent run per task (and a retrieval pass per
RAG question), so dataset size is a cost bound.  Oversized files,
runaway task/question counts, non-strict JSON, typo'd fields, and
vacuous expectations must fail as classified dataset errors instead
of loading silently or crashing bare.
"""

import copy
import json

import pytest

from app.evaluation.dataset import (
    MAX_DATASET_BYTES,
    MAX_DATASET_TASKS,
    EvaluationDatasetError,
    load_evaluation_dataset,
)
from app.rag.evaluation.dataset import (
    MAX_DATASET_QUESTIONS,
    RagEvaluationDatasetError,
    load_rag_evaluation_dataset,
)


def shipped_payload():
    return json.loads(load_evaluation_dataset().model_dump_json())


def write(tmp_path, payload):
    path = tmp_path / "dataset.json"
    if isinstance(payload, bytes):
        path.write_bytes(payload)
    else:
        path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_oversized_dataset_file_names_the_limit(tmp_path):
    path = write(tmp_path, b" " * (MAX_DATASET_BYTES + 1))

    with pytest.raises(
        EvaluationDatasetError, match=f"{MAX_DATASET_BYTES}-byte limit"
    ):
        load_evaluation_dataset(path)


def test_task_count_is_capped(tmp_path):
    payload = shipped_payload()
    tasks = []
    for index in range(MAX_DATASET_TASKS + 1):
        task = copy.deepcopy(payload["tasks"][index % len(payload["tasks"])])
        task["id"] = f"task-{index:04d}"
        tasks.append(task)
    payload["tasks"] = tasks

    with pytest.raises(EvaluationDatasetError, match="invalid"):
        load_evaluation_dataset(write(tmp_path, payload))


@pytest.mark.parametrize(
    "raw",
    [
        b'{"version": 1, \xff}',
        ('{"version": 1, "tasks": ' + "[" * 20000 + "]" * 20000 + "}").encode(),
        ('{"version": ' + "9" * 5000 + ', "tasks": []}').encode(),
    ],
)
def test_undecodable_or_non_strict_json_is_classified(tmp_path, raw):
    with pytest.raises(EvaluationDatasetError, match="cannot load"):
        load_evaluation_dataset(write(tmp_path, raw))


def test_nan_expected_argument_is_rejected(tmp_path):
    payload = shipped_payload()
    payload["tasks"][0]["expected"]["tools"] = [
        {"name": "calculator", "arguments": {"x": float("nan")}}
    ]

    with pytest.raises(EvaluationDatasetError, match="non-finite"):
        load_evaluation_dataset(write(tmp_path, payload))


@pytest.mark.parametrize(
    "mutate",
    [
        lambda p: p.update({"extra_top_level": True}),
        lambda p: p["tasks"][0].update({"typo_field": 1}),
        lambda p: p["tasks"][0]["expected"].update(
            {"result_contain": "42"}
        ),
        lambda p: p.update({"version": True}),
        lambda p: p["tasks"][0].update(
            {"expected": {"status": "completed", "result_contains": ""}}
        ),
    ],
)
def test_typo_fields_and_vacuous_expectations_are_rejected(
    tmp_path, mutate
):
    payload = shipped_payload()
    mutate(payload)

    with pytest.raises(EvaluationDatasetError, match="invalid"):
        load_evaluation_dataset(write(tmp_path, payload))


def test_exact_empty_result_expectation_stays_allowed(tmp_path):
    payload = shipped_payload()
    payload["tasks"][0]["expected"] = {
        "status": "completed",
        "result_equals": "",
    }

    dataset = load_evaluation_dataset(write(tmp_path, payload))

    assert dataset.tasks[0].expected.result_equals == ""


def test_rag_dataset_bounds_and_strictness(tmp_path):
    payload = json.loads(load_rag_evaluation_dataset().model_dump_json())

    oversized = write(tmp_path, b" " * (MAX_DATASET_BYTES + 1))
    with pytest.raises(
        RagEvaluationDatasetError, match=f"{MAX_DATASET_BYTES}-byte limit"
    ):
        load_rag_evaluation_dataset(oversized)

    questions = []
    for index in range(MAX_DATASET_QUESTIONS + 1):
        question = copy.deepcopy(
            payload["questions"][index % len(payload["questions"])]
        )
        question["id"] = f"question-{index:04d}"
        questions.append(question)
    too_many = write(
        tmp_path, {**payload, "questions": questions}
    )
    with pytest.raises(RagEvaluationDatasetError, match="invalid"):
        load_rag_evaluation_dataset(too_many)

    typo = copy.deepcopy(payload)
    typo["questions"][0]["expected_sourc"] = typo["questions"][0].pop(
        "expected_source"
    )
    with pytest.raises(RagEvaluationDatasetError, match="invalid"):
        load_rag_evaluation_dataset(write(tmp_path, typo))

    bool_top_k = {**payload, "top_k": True}
    with pytest.raises(RagEvaluationDatasetError, match="invalid"):
        load_rag_evaluation_dataset(write(tmp_path, bool_top_k))
