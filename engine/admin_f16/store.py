"""Transactional local order store with explicit versions and audit events."""
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import os
import sqlite3

APP_ID = 0x4D524731
VERSION = 1
PENDING, CONFIRMED, COMPLETED, CANCELLED = range(4)
STATES = ("Pendiente", "Confirmado", "Completado", "Cancelado")
SCHEMA = (
    """CREATE TABLE orders (
      id INTEGER PRIMARY KEY, customer TEXT NOT NULL CHECK(length(customer) BETWEEN 1 AND 80),
      first INTEGER NOT NULL CHECK(first BETWEEN 0 AND 16777215),
      second INTEGER NOT NULL CHECK(second BETWEEN 0 AND 16777215),
      total INTEGER NOT NULL CHECK(total BETWEEN 0 AND 16777215),
      status INTEGER NOT NULL CHECK(status BETWEEN 0 AND 3),
      generation INTEGER NOT NULL CHECK(generation BETWEEN 0 AND 2), created TEXT NOT NULL
    ) STRICT""",
    """CREATE TABLE movements (
      id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id),
      previous INTEGER CHECK(previous BETWEEN 0 AND 3),
      status INTEGER NOT NULL CHECK(status BETWEEN 0 AND 3),
      generation INTEGER NOT NULL CHECK(generation BETWEEN 0 AND 2), at TEXT NOT NULL,
      UNIQUE(order_id, generation)
    ) STRICT""",
    "CREATE INDEX orders_status_id ON orders(status, id DESC)",
)


class Rejected(ValueError):
    pass


@dataclass(frozen=True)
class Order:
    id: int
    customer: str
    first: int
    second: int
    total: int
    status: int
    generation: int
    created: str


@dataclass(frozen=True)
class Movement:
    previous: int | None
    status: int
    generation: int
    at: str


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path):
        target = Path(path)
        if str(target) != ":memory:":
            try:
                fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            except FileExistsError:
                pass
            else:
                os.close(fd)
        self.db = sqlite3.connect(target, timeout=5, isolation_level=None)
        try:
            self.db.execute("PRAGMA foreign_keys=ON")
            with self.transaction():
                app = self.db.execute("PRAGMA application_id").fetchone()[0]
                version = self.db.execute("PRAGMA user_version").fetchone()[0]
                tables = self.db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone()
                if not app and not version and not tables:
                    for statement in SCHEMA:
                        self.db.execute(statement)
                    self.db.execute(f"PRAGMA application_id={APP_ID}")
                    self.db.execute(f"PRAGMA user_version={VERSION}")
                elif (app, version) != (APP_ID, VERSION):
                    raise Rejected("La base de datos no pertenece a este perfil administrativo.")
        except BaseException:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def get(self, order_id):
        row = self.db.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
        if row is None:
            raise Rejected("El pedido no existe.")
        return Order(*row)

    def create(self, customer, first, second, total):
        at = timestamp()
        with self.transaction():
            cursor = self.db.execute(
                "INSERT INTO orders(customer,first,second,total,status,generation,created) VALUES (?,?,?,?,0,0,?)",
                (customer, first, second, total, at))
            order_id = cursor.lastrowid
            self.db.execute("INSERT INTO movements(order_id,previous,status,generation,at) VALUES (?,NULL,0,0,?)",
                            (order_id, at))
            return self.get(order_id)

    def transition(self, order_id, generation, select_next):
        with self.transaction():
            order = self.get(order_id)
            if order.generation != generation:
                raise Rejected("El pedido cambió. Selecciona su versión actual.")
            status = select_next(order.status)
            at = timestamp()
            self.db.execute("UPDATE orders SET status=?,generation=generation+1 WHERE id=?", (status, order_id))
            self.db.execute(
                "INSERT INTO movements(order_id,previous,status,generation,at) VALUES (?,?,?,?,?)",
                (order_id, order.status, status, generation + 1, at))
            return self.get(order_id)

    def list(self, status=None, limit=200, before=None):
        if type(limit) is not int or not 1 <= limit <= 200:
            raise Rejected("Límite de consulta inválido.")
        if status is not None and (type(status) is not int or not 0 <= status < len(STATES)):
            raise Rejected("Filtro de estado inválido.")
        if before is not None and (type(before) is not int or before < 1):
            raise Rejected("Cursor inválido.")
        clauses, args = [], []
        if status is not None:
            clauses.append("status=?")
            args.append(status)
        if before is not None:
            clauses.append("id<?")
            args.append(before)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        return tuple(Order(*row) for row in self.db.execute(
            "SELECT * FROM orders" + where + " ORDER BY id DESC LIMIT ?", (*args, limit)))

    def movements(self, order_id):
        return tuple(Movement(*row) for row in self.db.execute(
            "SELECT previous,status,generation,at FROM movements WHERE order_id=? ORDER BY generation",
            (order_id,)))

    def summary(self):
        totals = [0] * len(STATES)
        completed_total = 0
        for status, count, total in self.db.execute(
            "SELECT status,count(*),sum(total) FROM orders GROUP BY status"
        ):
            totals[status] = count
            if status == COMPLETED:
                completed_total = total
        return tuple(totals), completed_total
