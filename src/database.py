import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

DATABASE_URL = f"sqlite:///{os.path.join(DATA_DIR, 'finance.db')}"


engine = create_engine(
    DATABASE_URL, 
    connect_args={"check_same_thread": False},
    echo=False  
)

# Configuração da Sessão
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Classe Base para os modelos do SQLAlchemy 
class Base(DeclarativeBase):
    pass

# Dependência para obter a sessão do DB (útil para FastAPI/Agno)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()