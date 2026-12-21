from pathlib import Path
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, scoped_session, sessionmaker

engine = None
SessionLocal = None


class Base(DeclarativeBase):
    pass


def normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql://", 1)
    return url


def init_engine(database_url: str):
    global engine, SessionLocal
    normalized_url = normalize_database_url(database_url)

    connect_args = {}
    if normalized_url.startswith("sqlite:///"):
        sqlite_path = Path(normalized_url.replace("sqlite:///", "", 1))
        sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        connect_args = {"check_same_thread": False}

    engine = create_engine(
        normalized_url,
        connect_args=connect_args,
        pool_pre_ping=True,
        future=True,
    )

    if normalized_url.startswith("sqlite:///"):
        @event.listens_for(engine, "connect")
        def _enable_sqlite_fks(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    SessionLocal = scoped_session(
        sessionmaker(autocommit=False, autoflush=False, bind=engine)
    )
    return engine


def _ensure_schema_columns():
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    if "colleges" in tables:
        cols = {c["name"] for c in inspector.get_columns("colleges")}
        if "city" not in cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE colleges ADD COLUMN city VARCHAR(120)"))


def init_db():
    import backend.models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    _ensure_schema_columns()


def get_db():
    return SessionLocal()


def remove_session(_exception=None):
    if SessionLocal is not None:
        SessionLocal.remove()
