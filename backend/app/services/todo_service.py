from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.todo import Todo
from app.schemas.todo import TodoCreate, TodoUpdate


def create_todo(db: Session, user_id: int, todo_data: TodoCreate) -> Todo:
    todo = Todo(
        user_id=user_id,
        title=todo_data.title,
        description=todo_data.description,
        status=todo_data.status,
        priority=todo_data.priority,
        due_date=todo_data.due_date,
    )

    if todo.status == "done":
        todo.completed_at = datetime.now(UTC)

    db.add(todo)
    db.commit()
    db.refresh(todo)
    return todo


def get_todos(db: Session, user_id: int) -> list[Todo]:
    statement = (
        select(Todo)
        .where(Todo.user_id == user_id)
        .order_by(Todo.start_date.desc())
    )
    return list(db.scalars(statement).all())


def get_todo(db: Session, user_id: int, todo_id: int) -> Todo | None:
    statement = select(Todo).where(
        Todo.todo_id == todo_id,
        Todo.user_id == user_id,
    )
    return db.scalars(statement).first()


def update_todo(
    db: Session,
    todo: Todo,
    todo_data: TodoUpdate,
) -> Todo:
    updates = todo_data.model_dump(exclude_unset=True)

    for field, value in updates.items():
        setattr(todo, field, value)

    if "status" in updates:
        if updates["status"] == "done":
            todo.completed_at = datetime.now(UTC)
        else:
            todo.completed_at = None

    db.commit()
    db.refresh(todo)
    return todo


def delete_todo(db: Session, todo: Todo) -> None:
    db.delete(todo)
    db.commit()