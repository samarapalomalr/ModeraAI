import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

# Local: usa ./moderaai.db. No Docker, o docker-compose define DATABASE_URL
# apontando para o volume persistente (sqlite:////data/moderaai.db).
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./moderaai.db")

# connect_args={"check_same_thread": False} é obrigatório para SQLite no FastAPI
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    """Gera uma sessão de banco por requisição e fecha ao finalizar."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_schema():
    """Cria as tabelas e aplica migrações simples em bancos já existentes.

    create_all não altera tabelas antigas; aqui adicionamos colunas novas
    para que bancos criados antes da autenticação continuem funcionando.
    """
    Base.metadata.create_all(bind=engine)
    columns = {c["name"] for c in inspect(engine).get_columns("audits")}
    if "user_id" not in columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE audits ADD COLUMN user_id INTEGER REFERENCES users(id)"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_audits_user_id ON audits (user_id)"))
