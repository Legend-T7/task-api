from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

tasks_db = [
    {"id": 1, "title": "Setup server", "done": True},
    {"id": 2, "title": "Build root endpoint", "done": True},
    {"id": 3, "title": "Complete Stage 2", "done": False}
]

class TaskCreate(BaseModel):
    title: str

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    done: Optional[bool] = None

@app.get("/")
def hello_server():
    return {
        "name": "Task API",
        "version": "1.0",
        "endpoints": ["/tasks"]
    }

@app.get("/health")
def check_health():
    return {"status": "ok"}

@app.get("/tasks")
def get_all_tasks():
    return tasks_db

@app.get("/tasks/{task_id}")
def get_single_task(task_id: int):
    for task in tasks_db:
        if task["id"] == task_id:
            return task

    raise HTTPException(
        status_code=404,
        detail=f"Task {task_id} not found"
    )

@app.post("/tasks", status_code=201)
def create_task(task: TaskCreate):
    if task.title.strip() == "":
        raise HTTPException(
            status_code=400,
            detail="Title cannot be empty or contain only whitespace."
        )

    new_id = max(t["id"] for t in tasks_db) + 1

    new_task = {
        "id": new_id,
        "title": task.title,
        "done": False
    }

    tasks_db.append(new_task)

    return new_task

@app.put("/tasks/{task_id}")
def update_task(task_id: int, task: TaskUpdate):
    for t in tasks_db:
        if t["id"] == task_id:

            if task.title is not None:
                if task.title.strip() == "":
                    raise HTTPException(
                        status_code=400,
                        detail="Title cannot be empty or contain only whitespace."
                    )
                t["title"] = task.title

            if task.done is not None:
                t["done"] = task.done

            return t

    raise HTTPException(
        status_code=404,
        detail=f"Task {task_id} not found"
    )

@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int):
    for i, task in enumerate(tasks_db):
        if task["id"] == task_id:
            tasks_db.pop(i)
            return

    raise HTTPException(
        status_code=404,
        detail=f"Task {task_id} not found"
    )