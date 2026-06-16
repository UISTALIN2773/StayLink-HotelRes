import sqlite3
from pathlib import Path

from .utils import now_ts
from .security import hash_password


class Database:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.conn = sqlite3.connect(str(db_path))
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.cursor = self.conn.cursor()

    def close(self):
        try:
            self.conn.close()
        except Exception:
            pass

    def commit(self):
        self.conn.commit()

    def _table_columns(self, table: str) -> set[str]:
        self.cursor.execute(f"PRAGMA table_info({table})")
        return {row[1] for row in self.cursor.fetchall()}

    def migrate(self):
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS habitaciones (
                id INTEGER PRIMARY KEY,
                numero TEXT UNIQUE,
                tipo TEXT,
                precio REAL,
                estado TEXT DEFAULT 'disponible'
            )
            """
        )

        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS reservas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                habitacion_id INTEGER,
                nombre_huesped TEXT,
                dni TEXT,
                telefono TEXT,
                fecha_entrada TEXT,
                fecha_salida TEXT,
                noches INTEGER,
                precio_total REAL,
                adelanto REAL DEFAULT 0,
                estado TEXT DEFAULT 'activa',
                fecha_checkin TEXT,
                fecha_checkout TEXT,
                FOREIGN KEY (habitacion_id) REFERENCES habitaciones (id)
            )
            """
        )

        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS consumos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reserva_id INTEGER,
                concepto TEXT,
                monto REAL,
                fecha TEXT,
                FOREIGN KEY (reserva_id) REFERENCES reservas (id)
            )
            """
        )

        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS productos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT UNIQUE,
                precio REAL,
                activo INTEGER DEFAULT 1
            )
            """
        )

        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS huespedes (
                dni TEXT PRIMARY KEY,
                nombre TEXT,
                telefono TEXT,
                vip INTEGER DEFAULT 0,
                blacklist INTEGER DEFAULT 0,
                notas TEXT DEFAULT ''
            )
            """
        )

        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS pagos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reserva_id INTEGER,
                tipo_pago TEXT,
                monto REAL,
                fecha TEXT,
                FOREIGN KEY (reserva_id) REFERENCES reservas (id)
            )
            """
        )

        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS hotel_config (
                key TEXT PRIMARY KEY,
                value TEXT
            )
            """
        )

        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE,
                salt TEXT,
                password_hash TEXT,
                role TEXT DEFAULT 'recepcionista',
                activo INTEGER DEFAULT 1,
                created_at TEXT
            )
            """
        )

        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS limpieza_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                habitacion_id INTEGER,
                usuario TEXT,
                accion TEXT,
                fecha TEXT,
                FOREIGN KEY (habitacion_id) REFERENCES habitaciones (id)
            )
            """
        )

        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS caja_sesiones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                opened_at TEXT,
                opened_by TEXT,
                opening_amount REAL DEFAULT 0,
                closed_at TEXT,
                closed_by TEXT,
                closing_amount REAL DEFAULT 0,
                notes TEXT DEFAULT ''
            )
            """
        )

        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT,
                usuario TEXT,
                accion TEXT,
                entidad TEXT,
                entidad_id INTEGER,
                detalle TEXT
            )
            """
        )

        hab_cols = self._table_columns("habitaciones")
        if "notas" not in hab_cols:
            self.cursor.execute("ALTER TABLE habitaciones ADD COLUMN notas TEXT DEFAULT ''")
        if "updated_at" not in hab_cols:
            self.cursor.execute("ALTER TABLE habitaciones ADD COLUMN updated_at TEXT")

        prod_cols = self._table_columns("productos")
        if "stock" not in prod_cols:
            self.cursor.execute("ALTER TABLE productos ADD COLUMN stock INTEGER")

        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_reservas_habitacion_estado ON reservas(habitacion_id, estado)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_reservas_fechas ON reservas(fecha_entrada, fecha_salida)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_consumos_reserva ON consumos(reserva_id)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_pagos_reserva ON pagos(reserva_id)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_pagos_fecha ON pagos(fecha)")
        self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_productos_activo ON productos(activo)")

        self.commit()
        self._ensure_defaults()

    def _ensure_defaults(self):
        self.cursor.execute("SELECT COUNT(*) FROM habitaciones")
        if self.cursor.fetchone()[0] == 0:
            habitaciones = [
                ("101", "Simple", 80.0, "disponible"),
                ("102", "Simple", 80.0, "disponible"),
                ("103", "Doble", 120.0, "disponible"),
                ("104", "Doble", 120.0, "disponible"),
                ("201", "Matrimonial", 150.0, "disponible"),
                ("202", "Matrimonial", 150.0, "disponible"),
                ("203", "Suite", 250.0, "disponible"),
            ]
            self.cursor.executemany(
                "INSERT INTO habitaciones (numero, tipo, precio, estado, updated_at) VALUES (?, ?, ?, ?, ?)",
                [(n, t, p, e, now_ts()) for (n, t, p, e) in habitaciones],
            )
            self.commit()

        self.cursor.execute("SELECT COUNT(*) FROM productos")
        if self.cursor.fetchone()[0] == 0:
            productos = [
                ("Agua", 3.0),
                ("Gaseosa", 5.0),
                ("Cerveza", 8.0),
                ("Snack", 4.0),
                ("Lavandería", 15.0),
                ("Late check-out", 30.0),
            ]
            self.cursor.executemany(
                "INSERT INTO productos (nombre, precio, activo, stock) VALUES (?, ?, 1, NULL)",
                productos,
            )
            self.commit()

        self.cursor.execute("SELECT COUNT(*) FROM usuarios")
        if self.cursor.fetchone()[0] == 0:
            salt, pw_hash = hash_password("admin123")
            self.cursor.execute(
                "INSERT INTO usuarios (username, salt, password_hash, role, activo, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                ("admin", salt, pw_hash, "admin", 1, now_ts()),
            )
            self.commit()

        defaults = {
            "hotel_nombre": "HOTEL",
            "hotel_direccion": "",
            "hotel_ruc": "",
            "hotel_telefono": "",
            "hotel_logo_path": "",
            "appearance_mode": "dark",
            "backup_enabled": "1",
        }
        for k, v in defaults.items():
            self.cursor.execute("INSERT OR IGNORE INTO hotel_config (key, value) VALUES (?, ?)", (k, v))
        self.commit()

    def get_config(self, key: str, default: str = "") -> str:
        self.cursor.execute("SELECT value FROM hotel_config WHERE key = ?", (key,))
        row = self.cursor.fetchone()
        return row[0] if row else default

    def set_config(self, key: str, value: str):
        self.cursor.execute(
            "INSERT INTO hotel_config (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )
        self.commit()

    def log_audit(
        self,
        *,
        usuario: str | None,
        accion: str,
        entidad: str,
        entidad_id: int | None = None,
        detalle: str = "",
        fecha: str | None = None,
        commit: bool = True,
    ):
        self.cursor.execute(
            "INSERT INTO audit_log (fecha, usuario, accion, entidad, entidad_id, detalle) VALUES (?, ?, ?, ?, ?, ?)",
            (fecha or now_ts(), usuario or "", accion, entidad, entidad_id, detalle),
        )
        if commit:
            self.commit()

    def get_active_reserva_id(self, habitacion_id: int) -> int | None:
        self.cursor.execute(
            "SELECT id FROM reservas WHERE habitacion_id = ? AND estado = 'activa' ORDER BY id DESC LIMIT 1",
            (habitacion_id,),
        )
        row = self.cursor.fetchone()
        return int(row[0]) if row else None

    def list_products_for_sale(self) -> list[tuple[str, float, int | None]]:
        self.cursor.execute(
            """
            SELECT nombre, precio, stock
            FROM productos
            WHERE activo = 1 AND (stock IS NULL OR stock > 0)
            ORDER BY nombre
            """
        )
        rows = self.cursor.fetchall()
        out: list[tuple[str, float, int | None]] = []
        for n, p, s in rows:
            stock = None if s is None else int(s)
            out.append((str(n), float(p), stock))
        return out

    def add_consumo(
        self,
        *,
        reserva_id: int,
        concepto: str,
        monto: float,
        fecha: str | None = None,
        usuario: str | None = None,
        producto_nombre: str | None = None,
        producto_qty: int | None = None,
        commit: bool = True,
    ):
        if producto_nombre and producto_qty and producto_qty > 0:
            self.cursor.execute("SELECT stock FROM productos WHERE nombre = ? AND activo = 1", (producto_nombre,))
            row = self.cursor.fetchone()
            stock = row[0] if row else None
            if stock is not None and int(stock) < int(producto_qty):
                raise ValueError("Stock insuficiente")

        self.cursor.execute(
            "INSERT INTO consumos (reserva_id, concepto, monto, fecha) VALUES (?, ?, ?, ?)",
            (reserva_id, concepto, float(monto), fecha or now_ts()),
        )

        if producto_nombre and producto_qty and producto_qty > 0:
            self.cursor.execute(
                """
                UPDATE productos
                SET stock = stock - ?
                WHERE nombre = ? AND activo = 1 AND stock IS NOT NULL
                """,
                (int(producto_qty), producto_nombre),
            )

        try:
            self.log_audit(
                usuario=usuario,
                accion="consumo_add",
                entidad="reserva",
                entidad_id=int(reserva_id),
                detalle=f"{concepto} | S/ {float(monto):.2f}",
                fecha=fecha,
                commit=False,
            )
        except Exception:
            pass

        if commit:
            self.commit()
