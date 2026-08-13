import os
from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

# ==========================
# Database Initialization
# ==========================

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "postgres://postgres:dev@localhost:5432/tasks")
# Connect to Postgres using dict_row so rows behave like native Python dictionaries
connection = psycopg.connect(DATABASE_URL, row_factory=dict_row)
cursor = connection.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS tasks (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    done BOOLEAN NOT NULL DEFAULT FALSE
)
""")
connection.commit()

# Insert sample tasks only on the first run
cursor.execute("SELECT COUNT(*) FROM tasks")
count = cursor.fetchone()["count"]

if count == 0:
    cursor.executemany(
        "INSERT INTO tasks (title, done) VALUES (%s, %s)",
        [
            ("Setup server", True),
            ("Build root endpoint", True),
            ("Complete Stage 2", False)
        ]
    )
    connection.commit()

# ==========================
# Models
# ==========================

class TaskCreate(BaseModel):
    title: str

class TaskUpdate(BaseModel):
    title: str
    done: bool

# ==========================
# Routes
# ==========================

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
    cursor.execute("SELECT id, title, done FROM tasks")
    # Returns a list of dictionaries directly—no loops needed!
    return cursor.fetchall()


@app.get("/tasks/{task_id}")
def get_single_task(task_id: int):
    cursor.execute(
        "SELECT id, title, done FROM tasks WHERE id = %s",
        (task_id,)
    )
    task = cursor.fetchone()

    if task is None:
        raise HTTPException(
            status_code=404,
            detail=f"Task {task_id} not found"
        )

    return task


@app.post("/tasks", status_code=201)
def create_task(task: TaskCreate):
    if task.title.strip() == "":
        raise HTTPException(
            status_code=400,
            detail="Title cannot be empty or contain only whitespace."
        )

    # Postgres uses RETURNING id to get the new task's ID
    cursor.execute(
        "INSERT INTO tasks (title, done) VALUES (%s, %s) RETURNING id",
        (task.title, False)
    )
    new_id = cursor.fetchone()["id"]
    connection.commit()

    return {
        "id": new_id,
        "title": task.title,
        "done": False
    }


@app.put("/tasks/{task_id}")
def update_task(task_id: int, task: TaskUpdate):
    if task.title.strip() == "":
        raise HTTPException(
            status_code=400,
            detail="Title cannot be empty or contain only whitespace."
        )

    cursor.execute(
        "UPDATE tasks SET title = %s, done = %s WHERE id = %s",
        (task.title, task.done, task_id)
    )
    connection.commit()

    if cursor.rowcount == 0:
        raise HTTPException(
            status_code=404,
            detail=f"Task {task_id} not found"
        )

    return {
        "id": task_id,
        "title": task.title,
        "done": task.done
    }


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int):
    cursor.execute(
        "DELETE FROM tasks WHERE id = %s",
        (task_id,)
    )
    connection.commit()

    if cursor.rowcount == 0:
        raise HTTPException(
            status_code=404,
            detail=f"Task {task_id} not found"
        )