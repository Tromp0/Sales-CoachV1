import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "158.179.222.3"),
    "port": int(os.getenv("DB_PORT", 5432)),
    "dbname": os.getenv("DB_NAME", "casademunt"),
    "user": os.getenv("DB_USER", "casademunt"),
    "password": os.getenv("DB_PASSWORD", ""),
}

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS llamadas (
    id SERIAL PRIMARY KEY,
    cliente_nombre VARCHAR(255),
    transcripcion TEXT,
    resumen TEXT,
    outcome VARCHAR(50),
    duracion_min INTEGER,
    fecha TIMESTAMP DEFAULT NOW()
);
"""


class CallDB:
    def __init__(self):
        self._conn = None
        self._available = False
        self._connect()

    def _connect(self):
        try:
            import psycopg2
            self._conn = psycopg2.connect(**DB_CONFIG)
            self._conn.autocommit = True
            with self._conn.cursor() as cur:
                cur.execute(CREATE_TABLE_SQL)
            self._available = True
        except Exception as e:
            self._conn = None
            self._available = False

    @property
    def available(self) -> bool:
        return self._available

    def save_call(
        self,
        transcript: str,
        summary: str,
        cliente_nombre: str,
        outcome: str,
        duracion_min: int,
    ) -> bool:
        if not self._available or not self._conn:
            return False
        try:
            import psycopg2
            with self._conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO llamadas
                        (cliente_nombre, transcripcion, resumen, outcome, duracion_min, fecha)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        cliente_nombre,
                        transcript,
                        summary,
                        outcome,
                        duracion_min,
                        datetime.now(),
                    ),
                )
            return True
        except Exception:
            try:
                self._connect()
            except Exception:
                pass
            return False

    def get_cliente_id(self, nombre: str) -> str | None:
        if not self._available or not self._conn:
            return None
        try:
            with self._conn.cursor() as cur:
                cur.execute(
                    "SELECT id FROM clientes WHERE nombre ILIKE %s LIMIT 1",
                    (f"%{nombre}%",),
                )
                row = cur.fetchone()
                return str(row[0]) if row else None
        except Exception:
            return None
