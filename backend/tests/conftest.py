from collections.abc import Generator

import pytest
from sqlmodel import Session, SQLModel, create_engine


@pytest.fixture()
def memory_session() -> Generator[Session, None, None]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    from app.db import models  # noqa: F401  # 确保测试库建表前已注册模型

    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
