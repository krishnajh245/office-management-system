"""
database.py — SQLite persistence layer for the Employee Management System.
Provides full CRUD operations, full-text search, aggregate statistics,
and first-run sample-data seeding.
"""

import sqlite3
import os
from typing import List, Optional

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "employees.db")

SAMPLE_DATA = [
    ("salman",   "khan",  "Engineering",     "Software Engineer",  "alice.j@company.com",  "555-0101", 85000.0, "2022-03-15"),

]


class Database:
    """SQLite-backed persistence layer for the Employee Management System."""

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._init_schema()

    # ------------------------------------------------------------------ #
    #  Internal helpers                                                    #
    # ------------------------------------------------------------------ #

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self):
        with self._conn() as c:
            c.execute("""
                CREATE TABLE IF NOT EXISTS employees (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    first_name  TEXT    NOT NULL,
                    last_name   TEXT    NOT NULL,
                    department  TEXT    NOT NULL,
                    position    TEXT    NOT NULL,
                    email       TEXT    UNIQUE NOT NULL,
                    phone       TEXT,
                    salary      REAL,
                    hire_date   TEXT,
                    created_at  TEXT    DEFAULT CURRENT_TIMESTAMP
                )
            """)
            c.commit()

    # ------------------------------------------------------------------ #
    #  CRUD                                                                #
    # ------------------------------------------------------------------ #

    def create(
        self,
        first_name: str,
        last_name: str,
        department: str,
        position: str,
        email: str,
        phone: Optional[str] = None,
        salary: Optional[float] = None,
        hire_date: Optional[str] = None,
    ) -> int:
        """Insert a new employee row and return the new row id."""
        with self._conn() as c:
            cur = c.execute(
                """INSERT INTO employees
                       (first_name, last_name, department, position,
                        email, phone, salary, hire_date)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (first_name, last_name, department, position,
                 email, phone, salary, hire_date),
            )
            c.commit()
            return cur.lastrowid

    def read_all(self) -> List[sqlite3.Row]:
        """Return every employee ordered alphabetically."""
        with self._conn() as c:
            return c.execute(
                "SELECT * FROM employees ORDER BY last_name, first_name"
            ).fetchall()

    def read_one(self, employee_id: int) -> Optional[sqlite3.Row]:
        """Return a single employee by primary key, or None."""
        with self._conn() as c:
            return c.execute(
                "SELECT * FROM employees WHERE id = ?", (employee_id,)
            ).fetchone()

    def update(
        self,
        employee_id: int,
        first_name: str,
        last_name: str,
        department: str,
        position: str,
        email: str,
        phone: Optional[str] = None,
        salary: Optional[float] = None,
        hire_date: Optional[str] = None,
    ):
        """Update all mutable fields for an existing employee."""
        with self._conn() as c:
            c.execute(
                """UPDATE employees
                      SET first_name=?, last_name=?, department=?, position=?,
                          email=?, phone=?, salary=?, hire_date=?
                    WHERE id=?""",
                (first_name, last_name, department, position,
                 email, phone, salary, hire_date, employee_id),
            )
            c.commit()

    def delete(self, employee_id: int):
        """Permanently remove an employee record."""
        with self._conn() as c:
            c.execute("DELETE FROM employees WHERE id = ?", (employee_id,))
            c.commit()

    # ------------------------------------------------------------------ #
    #  Query helpers                                                       #
    # ------------------------------------------------------------------ #

    def search(self, query: str) -> List[sqlite3.Row]:
        """Full-text search across name, department, position, email, phone."""
        p = f"%{query}%"
        with self._conn() as c:
            return c.execute(
                """SELECT * FROM employees
                    WHERE first_name LIKE ? OR last_name  LIKE ?
                       OR department LIKE ? OR position   LIKE ?
                       OR email      LIKE ? OR phone      LIKE ?
                    ORDER BY last_name, first_name""",
                (p, p, p, p, p, p),
            ).fetchall()

    def get_stats(self) -> dict:
        """Return aggregate statistics for the dashboard."""
        with self._conn() as c:
            total   = c.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
            depts   = c.execute(
                "SELECT COUNT(DISTINCT department) FROM employees"
            ).fetchone()[0]
            avg_sal = c.execute(
                "SELECT AVG(salary) FROM employees WHERE salary IS NOT NULL"
            ).fetchone()[0]
            return {
                "total":      total,
                "departments": depts,
                "avg_salary":  avg_sal or 0.0,
            }

    def seed_sample_data(self) -> bool:
        """
        Insert sample rows only when the table is empty.
        Returns True if data was seeded, False if rows already existed.
        """
        if self.read_all():
            return False
        for row in SAMPLE_DATA:
            try:
                self.create(*row)
            except sqlite3.IntegrityError:
                pass
        return True
