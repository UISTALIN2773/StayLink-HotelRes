from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "hotel.db"
BACKUP_DIR = BASE_DIR / "backups"

ROOM_STATES = {
    "disponible": {"label": "Disponible", "color": "#2ecc71"},
    "ocupada": {"label": "Ocupada", "color": "#e74c3c"},
    "limpieza": {"label": "Limpieza", "color": "#f1c40f"},
    "mantenimiento": {"label": "Mantenimiento", "color": "#7f8c8d"},
}

PAYMENT_TYPES = ["Efectivo", "Tarjeta", "Transferencia", "Yape", "Plin"]

