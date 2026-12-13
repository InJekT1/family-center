import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Если запущено в облаке Amvera (папка /data существует) — сохраняем в /data/family.db, иначе локально
if os.path.exists("/data"):
    SQLALCHEMY_DATABASE_URL = "sqlite:////data/family.db"
else:
    SQLALCHEMY_DATABASE_URL = "sqlite:///./family.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False, "timeout": 30},
    pool_pre_ping=True,
)

# SQLite concurrency and referential-integrity defaults.
from sqlalchemy import event

@event.listens_for(engine, "connect")
def _configure_sqlite(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA busy_timeout=30000")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.close()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
