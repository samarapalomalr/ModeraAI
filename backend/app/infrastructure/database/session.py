import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

# No Docker, o docker-compose monta a DATABASE_URL do PostgreSQL
# (postgresql+psycopg://usuario:senha@postgres:5432/banco).
# Fora do Docker, sem DATABASE_URL, usa um SQLite local (./moderaai.db).
DATABASE_URL = os.getenv("DATABASE_URL") or "sqlite:///./moderaai.db"
IS_SQLITE = DATABASE_URL.startswith("sqlite")

if IS_SQLITE:
    # check_same_thread=False é obrigatório para SQLite no FastAPI
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    # pool_pre_ping descarta conexões que o Postgres encerrou (ex.: após reiniciar o container)
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)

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
