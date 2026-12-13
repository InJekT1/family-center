import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Если запущено в облаке Amvera (папка /data существует) — сохраняем в /data/family.db, иначе локально
if os.path.exists("/data"):
    SQLALCHEMY_DATABASE_URL = "sqlite:////data/family.db"
else:
    SQLALCHEMY_DATABASE_URL = "sqlite:///./family.db"

engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
