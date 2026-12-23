from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .. import config

_args = {"check_same_thread": False} if config.DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(config.DATABASE_URL, connect_args=_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """Her istek için bir oturum açar. Commit işlemini servisi çağıran katman yapar."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def db_guncelle():
    """Tabloları oluşturur ve eksik sütunları (ALTER TABLE) ekler."""
    from sqlalchemy import inspect, text
    Base.metadata.create_all(engine)
    with engine.connect() as conn:
        try:
            cols = [c["name"] for c in inspect(conn).get_columns("kitap")]
            if "kapak_dosya" not in cols:
                conn.execute(text("ALTER TABLE kitap ADD COLUMN kapak_dosya VARCHAR(255)"))
                conn.commit()
        except Exception:
            pass

