# database.py
import os
import sqlite3
from datetime import datetime

DB_DIR = "data"
DB_PATH = os.path.join(DB_DIR, "estoque.db")


class Database:
    def __init__(self):
        os.makedirs(DB_DIR, exist_ok=True)
        self.conn = sqlite3.connect(DB_PATH)
        self.conn.row_factory = sqlite3.Row
        self.create_tables()

    def create_tables(self):
        c = self.conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS pecas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                marca TEXT,
                modelo TEXT,
                ano INTEGER,
                quantidade INTEGER DEFAULT 0,
                local TEXT,
                quem_comprou TEXT,
                quem_vendeu TEXT,
                observacoes TEXT,
                data_entrada TEXT,
                data_saida TEXT
            )
        """)
        self.conn.commit()

    def add(self, dados):
        c = self.conn.cursor()
        c.execute(
            """
            INSERT INTO pecas
            (nome, marca, modelo, ano, quantidade, local, quem_comprou, quem_vendeu, observacoes, data_entrada)
            VALUES (:nome, :marca, :modelo, :ano, :quantidade, :local, :quem_comprou, :quem_vendeu, :observacoes, :data_entrada)
        """,
            dados,
        )
        self.conn.commit()

    def update(self, peca_id, dados):
        dados["id"] = peca_id
        c = self.conn.cursor()
        c.execute(
            """
            UPDATE pecas SET
            nome=:nome,
            marca=:marca,
            modelo=:modelo,
            ano=:ano,
            quantidade=:quantidade,
            local=:local,
            quem_comprou=:quem_comprou,
            quem_vendeu=:quem_vendeu,
            observacoes=:observacoes
            WHERE id=:id
        """,
            dados,
        )
        self.conn.commit()

    def delete(self, peca_id):
        c = self.conn.cursor()
        c.execute("DELETE FROM pecas WHERE id=?", (peca_id,))
        self.conn.commit()

    def list_all(self, filtro=None):
        c = self.conn.cursor()
        if filtro:
            like = f"%{filtro}%"
            c.execute(
                """
                SELECT * FROM pecas
                WHERE nome LIKE ? OR marca LIKE ? OR modelo LIKE ? OR local LIKE ?
                ORDER BY id DESC
            """,
                (like, like, like, like),
            )
        else:
            c.execute("SELECT * FROM pecas ORDER BY id DESC")
        return c.fetchall()

    def get(self, peca_id):
        c = self.conn.cursor()
        c.execute("SELECT * FROM pecas WHERE id=?", (peca_id,))
        return c.fetchone()

    def alterar_quantidade(self, peca_id, delta):
        peca = self.get(peca_id)
        if not peca:
            raise ValueError("Peça não encontrada.")

        nova_qtd = peca["quantidade"] + delta
        if nova_qtd < 0:
            raise ValueError("Estoque insuficiente.")

        c = self.conn.cursor()
        c.execute(
            """
            UPDATE pecas SET quantidade=?, data_saida=?
            WHERE id=?
        """,
            (
                nova_qtd,
                datetime.now().isoformat() if delta < 0 else peca["data_saida"],
                peca_id,
            ),
        )
        self.conn.commit()

    def get_distinct_values(self, column):
        c = self.conn.cursor()
        query = f"SELECT DISTINCT {column} FROM pecas WHERE {column} IS NOT NULL AND {column} != ''"
        c.execute(query)
        rows = c.fetchall()
        return [row[0] for row in rows if row[0] is not None]

