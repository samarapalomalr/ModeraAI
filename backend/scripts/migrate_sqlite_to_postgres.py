"""Copia usuários e auditorias de um banco SQLite antigo para o banco atual (PostgreSQL).

Uso (com a stack do Docker no ar):
    docker compose run --rm -v moderaai_sqlite_data:/sqlite:ro backend \
        python scripts/migrate_sqlite_to_postgres.py /sqlite/moderaai.db

O destino é a DATABASE_URL do backend. Os IDs são preservados, então os
históricos continuam ligados às contas. Se o destino já tiver dados, nada é copiado.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, func, inspect, select, text  # noqa: E402

from app.infrastructure.database import models  # noqa: E402,F401  (registra as tabelas)
from app.infrastructure.database.session import Base, IS_SQLITE, engine, ensure_schema  # noqa: E402

TABLES = ["users", "audits"]  # ordem respeita a chave estrangeira audits.user_id -> users.id


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    path = sys.argv[1]
    if not os.path.isfile(path):
        print(f"Arquivo SQLite não encontrado: {path}")
        return 1
    if IS_SQLITE:
        print("DATABASE_URL aponta para SQLite; defina a URL do PostgreSQL antes de migrar.")
        return 1

    source = create_engine(f"sqlite:///{path}")
    source_tables = set(inspect(source).get_table_names())
    ensure_schema()

    with engine.begin() as dst:
        for name in TABLES:
            if dst.execute(select(func.count()).select_from(Base.metadata.tables[name])).scalar():
                print(f"A tabela '{name}' do PostgreSQL já tem dados. Migração cancelada (nada foi alterado).")
                return 1

        with source.connect() as src:
            for name in TABLES:
                table = Base.metadata.tables[name]
                if name not in source_tables:
                    print(f"{name}: não existe no SQLite, ignorada")
                    continue
                src_cols = {c["name"] for c in inspect(source).get_columns(name)}
                cols = [c for c in table.columns if c.name in src_cols]
                rows = [dict(r._mapping) for r in src.execute(select(*[text(c.name) for c in cols]).select_from(text(name)))]
                if rows:
                    dst.execute(table.insert(), rows)
                # Ajusta a sequência do id para continuar depois do maior id copiado.
                dst.execute(text(
                    f"SELECT setval(pg_get_serial_sequence('{name}', 'id'), "
                    f"COALESCE((SELECT MAX(id) FROM {name}), 0) + 1, false)"
                ))
                print(f"{name}: {len(rows)} registro(s) copiado(s)")

    print("Migração concluída.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
