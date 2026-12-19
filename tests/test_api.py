import pytest
from fastapi.testclient import TestClient

from app.main import app, tasks

client = TestClient(app)


@pytest.fixture(autouse=True)
def empty_tasks():
    tasks.clear()


def create(title="Write report"):
    return client.post("/tasks", json={"title": title}).json()


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_create_then_get_task():
    response = client.post("/tasks", json={"title": "Write report"})
    assert response.status_code == 201
    task = response.json()
    assert task["title"] == "Write report"
    assert task["done"] is False
    assert client.get(f"/tasks/{task['id']}").json() == task


def test_list_tasks():
    assert client.get("/tasks").json() == []
    first, second = create("one"), create("two")
    assert client.get("/tasks").json() == [first, second]


def test_update_task():
    task = create()
    response = client.put(f"/tasks/{task['id']}", json={"title": "Done!", "done": True})
    assert response.status_code == 200
    assert client.get(f"/tasks/{task['id']}").json() == {
        "id": task["id"], "title": "Done!", "done": True,
    }


def test_delete_task():
    task = create()
    assert client.delete(f"/tasks/{task['id']}").status_code == 204
    assert client.get(f"/tasks/{task['id']}").status_code == 404


@pytest.mark.parametrize("body", [{}, {"title": ""}, {"title": "x" * 101}])
def test_invalid_task_is_rejected(body):
    assert client.post("/tasks", json=body).status_code == 422


def test_unknown_task_returns_404():
    assert client.get("/tasks/999").status_code == 404
    assert client.put("/tasks/999", json={"title": "x"}).status_code == 404
    assert client.delete("/tasks/999").status_code == 404


def test_security_headers_are_set():
    headers = client.get("/tasks").headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["Cross-Origin-Resource-Policy"] == "same-origin"
