import sys
from pathlib import Path


def main():
    root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(root))

    from sqlalchemy import inspect
    from backend import create_app
    import backend.database as db_mod

    app = create_app()
    with app.app_context():
        inspector = inspect(db_mod.engine)
        tables = sorted(inspector.get_table_names())
        db_url = app.config["DATABASE_URL"]
        safe_target = db_url.split("@")[-1] if "@" in db_url else db_url
        print(f"Database initialized ({safe_target})")
        print(f"Tables ({len(tables)}): {', '.join(tables)}")


if __name__ == "__main__":
    main()
