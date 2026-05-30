from collections.abc import Generator

from sqlmodel import Session, SQLModel, create_engine

from app.core.config import DATA_DIR, DATABASE_URL

engine = create_engine(DATABASE_URL, echo=False, connect_args={"check_same_thread": False})


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    from app.db import models  # noqa: F401  # 确保模型先注册到 SQLModel metadata

    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
