from dataclasses import dataclass


@dataclass(frozen=True)
class Reserva:
    id: int
    nombre_huesped: str
    dni: str
    telefono: str
    fecha_entrada: str
    fecha_salida: str
    noches: int
    precio_total: float
    adelanto: float


@dataclass(frozen=True)
class Consumo:
    concepto: str
    monto: float
    fecha: str


@dataclass(frozen=True)
class Pago:
    tipo_pago: str
    monto: float
    fecha: str


@dataclass(frozen=True)
class TicketData:
    hotel_nombre: str
    hotel_direccion: str
    hotel_ruc: str
    hotel_telefono: str
    habitacion_numero: str
    reserva: Reserva
    consumos: list[Consumo]
    pagos: list[Pago]

