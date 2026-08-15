"""Apply pending migrations safely (adds missing columns on existing DBs)."""

from sqlalchemy import inspect, text

from app.database import engine


def ensure_schema():
    inspector = inspect(engine)
    if "tasks" not in inspector.get_table_names():
        return
    columns = {c["name"] for c in inspector.get_columns("tasks")}
    with engine.begin() as conn:
        if "assignee_name" not in columns:
            conn.execute(text("ALTER TABLE tasks ADD COLUMN assignee_name VARCHAR(255) NULL"))
        if "assignee_designation" not in columns:
            conn.execute(text("ALTER TABLE tasks ADD COLUMN assignee_designation VARCHAR(255) NULL"))


if __name__ == "__main__":
    ensure_schema()
    print("Schema check complete.")
