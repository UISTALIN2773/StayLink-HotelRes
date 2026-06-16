from .types import TicketData
from ..utils import now_ts


def build_ticket_text(data: TicketData) -> str:
    total_consumos = sum(float(c.monto) for c in data.consumos)
    total_pagos = sum(float(p.monto) for p in data.pagos)
    total_final = float(data.reserva.precio_total) + total_consumos - float(data.reserva.adelanto)
    if total_final < 0:
        total_final = 0.0

    header = data.hotel_nombre
    sub = []
    if data.hotel_direccion:
        sub.append(data.hotel_direccion)
    if data.hotel_ruc:
        sub.append(f"RUC: {data.hotel_ruc}")
    if data.hotel_telefono:
        sub.append(f"Tel: {data.hotel_telefono}")
    subline = " | ".join(sub) if sub else ""

    ticket = f"""{'='*50}
{header.center(50)}
{'='*50}
{subline.center(50) if subline else ''}

Fecha: {now_ts()}
Ticket N°: {data.reserva.id:06d}

{'─'*50}
DATOS DEL HUÉSPED
{'─'*50}
Nombre:      {data.reserva.nombre_huesped}
DNI:         {data.reserva.dni}
Teléfono:    {data.reserva.telefono}

{'─'*50}
DETALLE DE HOSPEDAJE
{'─'*50}
Habitación:  {data.habitacion_numero}
Entrada:     {data.reserva.fecha_entrada}
Salida:      {data.reserva.fecha_salida}
Noches:      {data.reserva.noches}

{'─'*50}
CARGOS
{'─'*50}
Hospedaje              S/ {float(data.reserva.precio_total):.2f}
"""

    if data.consumos:
        ticket += "\nConsumos Extras:\n"
        for c in data.consumos:
            concepto = str(c.concepto)[:20]
            ticket += f"{concepto:20s}   S/ {float(c.monto):>7.2f}\n"

    ticket += f"""
{'─'*50}
Subtotal:              S/ {float(data.reserva.precio_total) + total_consumos:>7.2f}
Adelanto:             -S/ {float(data.reserva.adelanto):>7.2f}
{'─'*50}
TOTAL:                 S/ {total_final:>7.2f}
"""

    if data.pagos:
        ticket += f"\nPagos registrados:      S/ {total_pagos:>7.2f}\n"
        for p in data.pagos:
            ticket += f"  • {p.tipo_pago:12s}  S/ {float(p.monto):>7.2f}  ({p.fecha})\n"

    ticket += f"""
{'='*50}
Gracias por su preferencia
{'='*50}
"""
    return ticket

