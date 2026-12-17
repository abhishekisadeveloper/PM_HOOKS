"""Manual smoke check for project/task database writes.

Run explicitly when debugging database connectivity:
    python scripts/smoke_db.py

This is intentionally outside pytest so the test suite never needs a live DB.
"""

from sqlalchemy import select

from pm_hook.db.session import SessionLocal
from pm_hook.models.project import Project
from pm_hook.models.task import Task


def main() -> None:
    db = SessionLocal()

    try:
        project = Project(
            name="PM Hooks",
            description="Project management assistant",
        )
        db.add(project)
        db.flush()

        project_id = project.id
        print(f"Created project ID: {project_id}")

        task = Task(
            project_id=project_id,
            title="Build first database operation",
            status="pending",
        )
        db.add(task)
        db.commit()

        saved_project = db.scalar(
            select(Project).where(Project.id == project_id)
        )
        saved_tasks = db.scalars(
            select(Task).where(Task.id == project_id)
        ).all()

        print(f"Retrieved project: {saved_project.name}")

        for saved_task in saved_tasks:
            print(f"Task: {saved_task.title}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
