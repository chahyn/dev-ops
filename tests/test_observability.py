import json
import logging

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.observability import JsonFormatter

client = TestClient(app)


@pytest.fixture
def logs():
    """Collects the JSON log lines written during a test."""
    lines = []

    class Collector(logging.Handler):
        def emit(self, record):
            lines.append(json.loads(self.format(record)))

    handler = Collector()
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger("task-api")
    logger.addHandler(handler)
    yield lines
    logger.removeHandler(handler)


def test_metrics_count_requests_by_route():
    client.get("/tasks/12345")
    body = client.get("/metrics").text
    assert 'http_requests_total{method="GET",path="/tasks/{task_id}",status="404"}' in body
    assert 'http_request_duration_seconds_count{method="GET",path="/tasks/{task_id}"}' in body


def test_request_is_logged_as_json_with_trace_id(logs):
    client.get("/tasks")
    entry = logs[-1]
    assert (entry["level"], entry["method"], entry["path"], entry["status"]) == (
        "INFO", "GET", "/tasks", 200)
    assert int(entry["trace_id"], 16) != 0


def test_unexpected_error_is_logged_and_hidden_from_client(logs, monkeypatch):
    def broken(task_id):
        raise RuntimeError("secret detail")

    monkeypatch.setattr("app.main.find_task", broken)
    response = client.get("/tasks/1")
    assert response.status_code == 500
    assert "secret detail" not in response.text
    assert logs[-1]["level"] == "ERROR"
    assert "secret detail" in logs[-1]["exception"]
