"""Task list REST API."""
from itertools import count

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.observability import setup_observability

app = FastAPI(title="Task List API", version="1.0.0")
setup_observability(app)


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    done: bool = False


class Task(TaskIn):
    id: int


# Tasks live in memory: they are lost when the service restarts.
tasks: dict[int, Task] = {}
next_id = count(1)


def find_task(task_id: int) -> Task:
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    return tasks[task_id]


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/tasks")
async def list_tasks() -> list[Task]:
    return list(tasks.values())


@app.post("/tasks", status_code=201)
async def create_task(data: TaskIn) -> Task:
    task = Task(id=next(next_id), **data.model_dump())
    tasks[task.id] = task
    return task


@app.get("/tasks/{task_id}")
async def get_task(task_id: int) -> Task:
    return find_task(task_id)


@app.put("/tasks/{task_id}")
async def update_task(task_id: int, data: TaskIn) -> Task:
    find_task(task_id)
    tasks[task_id] = Task(id=task_id, **data.model_dump())
    return tasks[task_id]


@app.delete("/tasks/{task_id}", status_code=204)
async def delete_task(task_id: int) -> None:
    find_task(task_id)
    del tasks[task_id]
