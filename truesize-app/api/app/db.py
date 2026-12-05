from sqlmodel import Session, SQLModel, create_engine

from . import config

_engine = None


def engine():
    global _engine
    if _engine is None:
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        config.FILES_DIR.mkdir(parents=True, exist_ok=True)
        _engine = create_engine(f"sqlite:///{config.DB_PATH}", connect_args={"check_same_thread": False})
    return _engine


def init_db():
    from . import models  # noqa: F401  (registers the tables)
    SQLModel.metadata.create_all(engine())
    add_missing_columns()


def add_missing_columns():
    """create_all does not alter existing tables. Add columns that newer code introduced, so an
    existing data folder keeps working."""
    from sqlalchemy import inspect, text
    insp = inspect(engine())
    with engine().begin() as c:
        for table in SQLModel.metadata.sorted_tables:
            have = {col["name"] for col in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name not in have:
                    kind = col.type.compile(engine().dialect)
                    default = ""
                    if col.default is not None and getattr(col.default, "is_scalar", False):
                        v = col.default.arg
                        default = f" DEFAULT {repr(v) if isinstance(v, str) else int(v) if isinstance(v, bool) else v}"
                    c.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {kind}{default}'))


def get_session():
    with Session(engine()) as s:
        yield s


def reset_engine():
    """Tests point DATA_DIR at a temp folder, then call this."""
    global _engine
    if _engine is not None:
        _engine.dispose()
    _engine = None
