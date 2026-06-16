import customtkinter as ctk
from tkinter import filedialog, messagebox, ttk
from datetime import datetime, timedelta
import csv
import os

from ...utils import now_ts, safe_float, today
from ..theme import colors, fonts, style_textbox
from ..widgets import confirm_destructive, icon_button, secondary_button, stat_card, surface_frame


class CashierViewMixin:
    def create_cashier_tab(self):
        tab = self.tabview.tab("💰 Caja/Reportes")
        c = colors()

        header = ctk.CTkFrame(tab, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(10, 6))
        ctk.CTkLabel(header, text="💰 Ventas / Caja", font=fonts()["h1"], text_color=c["text"]).pack(side="left")

        header_actions = ctk.CTkFrame(header, fg_color="transparent")
        header_actions.pack(side="right")
        icon_button(header_actions, "🔄", self.refresh_cashier).pack(side="left", padx=6)
        secondary_button(header_actions, "⬇️ HTML", self.export_report_html).pack(side="left", padx=6)
        secondary_button(header_actions, "⬇️ CSV", self.export_report_csv).pack(side="left", padx=6)

        caja_frame = surface_frame(tab, corner_radius=16)
        caja_frame.pack(fill="x", padx=10, pady=(0, 10))

        caja_header = ctk.CTkFrame(caja_frame, fg_color="transparent")
        caja_header.pack(fill="x", padx=12, pady=(12, 6))
        caja_header.grid_columnconfigure(0, weight=1)
        caja_header.grid_columnconfigure(1, weight=0)

        self.caja_status_label = ctk.CTkLabel(caja_header, text="CAJA", font=fonts()["h2"], text_color=c["muted"])
        self.caja_status_label.grid(row=0, column=0, sticky="w")

        caja_btns = ctk.CTkFrame(caja_header, fg_color="transparent")
        caja_btns.grid(row=0, column=1, sticky="e")
        self.caja_open_btn = secondary_button(caja_btns, "🔓 Abrir caja", self._caja_open_dialog)
        self.caja_open_btn.pack(side="left", padx=6)
        self.caja_close_btn = secondary_button(caja_btns, "🔒 Cerrar caja", self._caja_close_dialog)
        self.caja_close_btn.pack(side="left", padx=6)

        self.caja_meta_label = ctk.CTkLabel(caja_frame, text="", text_color=c["muted"], font=fonts()["small"])
        self.caja_meta_label.pack(fill="x", padx=12, pady=(0, 12))

        controls = surface_frame(tab, corner_radius=16)
        controls.pack(fill="x", padx=10, pady=(0, 10))
        controls_inner = ctk.CTkFrame(controls, fg_color="transparent")
        controls_inner.pack(fill="x", padx=12, pady=12)

        ctk.CTkLabel(controls_inner, text="Desde", text_color=c["muted"]).pack(side="left", padx=(0, 6))
        self.report_from = ctk.CTkEntry(controls_inner, width=140)
        self.report_from.pack(side="left", padx=6)
        ctk.CTkLabel(controls_inner, text="Hasta", text_color=c["muted"]).pack(side="left", padx=(10, 6))
        self.report_to = ctk.CTkEntry(controls_inner, width=140)
        self.report_to.pack(side="left", padx=6)

        t = today()
        self.report_from.insert(0, t)
        self.report_to.insert(0, t)

        def set_range(mode: str):
            now = datetime.now()
            if mode == "hoy":
                a = b = now.strftime("%Y-%m-%d")
            elif mode == "mes":
                a = now.replace(day=1).strftime("%Y-%m-%d")
                if now.month == 12:
                    end = datetime(now.year + 1, 1, 1) - timedelta(days=1)
                else:
                    end = datetime(now.year, now.month + 1, 1) - timedelta(days=1)
                b = end.strftime("%Y-%m-%d")
            else:
                a = f"{now.year}-01-01"
                b = f"{now.year}-12-31"
            self.report_from.delete(0, "end")
            self.report_from.insert(0, a)
            self.report_to.delete(0, "end")
            self.report_to.insert(0, b)
            self.refresh_cashier()

        secondary_button(controls_inner, "Hoy", lambda: set_range("hoy")).pack(side="left", padx=(12, 6))
        secondary_button(controls_inner, "Mes", lambda: set_range("mes")).pack(side="left", padx=6)
        secondary_button(controls_inner, "Año", lambda: set_range("anio")).pack(side="left", padx=6)

        stats = ctk.CTkFrame(tab, fg_color="transparent")
        stats.pack(fill="x", padx=10, pady=(0, 10))
        stats.grid_columnconfigure(0, weight=1)
        stats.grid_columnconfigure(1, weight=1)
        stats.grid_columnconfigure(2, weight=1)
        stats.grid_columnconfigure(3, weight=1)

        card1, self.kpi_total_value = stat_card(stats, "Total (rango)", "💵")
        card2, self.kpi_adelantos_value = stat_card(stats, "Adelantos", "🧾")
        card3, self.kpi_pagos_value = stat_card(stats, "Pagos", "💳")
        card4, self.kpi_ocupacion_value = stat_card(stats, "Ocupación", "🛏️")
        card1.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        card2.grid(row=0, column=1, sticky="nsew", padx=(0, 10))
        card3.grid(row=0, column=2, sticky="nsew", padx=(0, 10))
        card4.grid(row=0, column=3, sticky="nsew")

        movimientos_wrap = surface_frame(tab, corner_radius=16)
        movimientos_wrap.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        movimientos_header = ctk.CTkFrame(movimientos_wrap, fg_color="transparent")
        movimientos_header.pack(fill="x", padx=12, pady=(12, 8))
        ctk.CTkLabel(movimientos_header, text="📑 Movimientos", font=fonts()["h2"], text_color=c["text"]).pack(side="left")
        self.movimientos_hint = ctk.CTkLabel(
            movimientos_header, text="Adelantos y pagos del rango seleccionado", text_color=c["muted"], font=fonts()["small"]
        )
        self.movimientos_hint.pack(side="right")

        table_frame = ctk.CTkFrame(movimientos_wrap, fg_color="transparent")
        table_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        cols = ("Fecha", "Hora", "Tipo", "Huésped", "Monto")
        self.mov_tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=14)
        for col in cols:
            self.mov_tree.heading(col, text=col)
        self.mov_tree.column("Fecha", width=110, anchor="w")
        self.mov_tree.column("Hora", width=70, anchor="w")
        self.mov_tree.column("Tipo", width=120, anchor="w")
        self.mov_tree.column("Huésped", width=260, anchor="w")
        self.mov_tree.column("Monto", width=110, anchor="e")
        self.mov_tree.pack(fill="both", expand=True)

        self._caja_refresh_status()
        self.refresh_cashier()

    def _caja_get_open_session(self):
        self.cursor.execute(
            """
            SELECT id, opened_at, opened_by, COALESCE(opening_amount, 0)
            FROM caja_sesiones
            WHERE closed_at IS NULL
            ORDER BY opened_at DESC
            LIMIT 1
            """
        )
        return self.cursor.fetchone()

    def _caja_refresh_status(self):
        c = colors()
        row = self._caja_get_open_session()
        if not row:
            try:
                self.caja_status_label.configure(text="CAJA CERRADA", text_color=c["danger"])
            except Exception:
                pass
            try:
                self.caja_meta_label.configure(text="Abra caja para registrar adelantos y pagos.")
            except Exception:
                pass
            try:
                self.caja_open_btn.configure(state="normal")
            except Exception:
                pass
            try:
                self.caja_close_btn.configure(state="disabled")
            except Exception:
                pass
            return

        sid, opened_at, opened_by, opening_amount = row
        try:
            self.caja_status_label.configure(text="CAJA ABIERTA", text_color=c["success"])
        except Exception:
            pass
        try:
            self.cursor.execute(
                "SELECT COALESCE(SUM(adelanto), 0) FROM reservas WHERE fecha_checkin >= ?",
                (opened_at,),
            )
            adelantos = float(self.cursor.fetchone()[0] or 0)
            self.cursor.execute(
                "SELECT COALESCE(SUM(monto), 0) FROM pagos WHERE fecha >= ?",
                (opened_at,),
            )
            pagos = float(self.cursor.fetchone()[0] or 0)
            total = adelantos + pagos
        except Exception:
            total = 0.0

        try:
            self.caja_meta_label.configure(
                text=f"Apertura: {opened_at} | Por: {opened_by} | Inicial: S/ {float(opening_amount):.2f} | Mov.: S/ {float(total):.2f}"
            )
        except Exception:
            pass
        try:
            self.caja_open_btn.configure(state="disabled")
        except Exception:
            pass
        try:
            self.caja_close_btn.configure(state="normal")
        except Exception:
            pass

    def _caja_open_dialog(self):
        if self._caja_get_open_session():
            self._caja_refresh_status()
            return

        w = ctk.CTkToplevel(self.root)
        w.title("Abrir caja")
        w.geometry("420x220")
        w.transient(self.root)
        w.grab_set()

        c = colors()
        ctk.CTkLabel(w, text="Monto inicial (efectivo)", font=fonts()["h2"], text_color=c["text"]).pack(pady=(16, 8))
        amount = ctk.CTkEntry(w)
        amount.pack(fill="x", padx=16, pady=8)
        amount.insert(0, "0")

        def open_now():
            opening_amount = safe_float(amount.get(), 0.0)
            if opening_amount < 0:
                messagebox.showerror("Error", "Monto inicial inválido.")
                return
            self.cursor.execute(
                "INSERT INTO caja_sesiones (opened_at, opened_by, opening_amount) VALUES (?, ?, ?)",
                (now_ts(), getattr(self.session, "username", ""), float(opening_amount)),
            )
            self.db.commit()
            w.destroy()
            self._caja_refresh_status()
            self.refresh_cashier()

        secondary_button(w, "🔓 Abrir", open_now).pack(pady=(12, 0))

    def _caja_close_dialog(self):
        row = self._caja_get_open_session()
        if not row:
            self._caja_refresh_status()
            return

        sid, opened_at, opened_by, opening_amount = row

        w = ctk.CTkToplevel(self.root)
        w.title("Cerrar caja")
        w.geometry("520x320")
        w.transient(self.root)
        w.grab_set()

        c = colors()
        ctk.CTkLabel(w, text="Monto final (efectivo)", font=fonts()["h2"], text_color=c["text"]).pack(pady=(16, 8))
        amount = ctk.CTkEntry(w)
        amount.pack(fill="x", padx=16, pady=8)
        amount.insert(0, "0")

        ctk.CTkLabel(w, text="Nota (opcional)", text_color=c["muted"], font=fonts()["small"]).pack(anchor="w", padx=16, pady=(8, 0))
        notes = ctk.CTkTextbox(w, height=100)
        notes.pack(fill="both", expand=True, padx=16, pady=(4, 8))
        style_textbox(notes)

        def close_now():
            closing_amount = safe_float(amount.get(), 0.0)
            if closing_amount < 0:
                messagebox.showerror("Error", "Monto final inválido.")
                return
            if not confirm_destructive(
                self.root,
                "Cerrar caja",
                "¿Está seguro de cerrar la caja?\n\nEsta acción cerrará la sesión actual y no podrá modificarse después.",
                confirm_text="Sí, cerrar caja",
                cancel_text="No, volver",
            ):
                return
            closed_at = now_ts()
            self.cursor.execute(
                """
                UPDATE caja_sesiones
                SET closed_at = ?, closed_by = ?, closing_amount = ?, notes = ?
                WHERE id = ?
                """,
                (
                    closed_at,
                    getattr(self.session, "username", ""),
                    float(closing_amount),
                    (notes.get("1.0", "end").strip() if hasattr(notes, "get") else ""),
                    sid,
                ),
            )
            self.db.commit()
            try:
                self.cursor.execute(
                    "SELECT COALESCE(SUM(adelanto), 0) FROM reservas WHERE fecha_checkin >= ? AND fecha_checkin <= ?",
                    (opened_at, closed_at),
                )
                adelantos = float(self.cursor.fetchone()[0] or 0)
                self.cursor.execute(
                    "SELECT COALESCE(SUM(monto), 0) FROM pagos WHERE fecha >= ? AND fecha <= ?",
                    (opened_at, closed_at),
                )
                pagos = float(self.cursor.fetchone()[0] or 0)
                total = adelantos + pagos
            except Exception:
                total = 0.0
            w.destroy()
            self._caja_refresh_status()
            self.refresh_cashier()
            messagebox.showinfo(
                "Caja cerrada",
                f"Apertura: {opened_at} ({opened_by})\n"
                f"Inicial: S/ {float(opening_amount):.2f}\n"
                f"Movimientos: S/ {float(total):.2f}\n"
                f"Cierre: {closed_at}\n"
                f"Final: S/ {float(closing_amount):.2f}",
            )

        secondary_button(w, "🔒 Cerrar", close_now).pack(pady=(8, 12))

    def refresh_cashier(self):
        self._caja_refresh_status()
        date_from = self.report_from.get().strip() if hasattr(self, "report_from") else today()
        date_to = self.report_to.get().strip() if hasattr(self, "report_to") else today()

        self.cursor.execute(
            """
            SELECT COALESCE(SUM(adelanto), 0)
            FROM reservas
            WHERE DATE(fecha_checkin) BETWEEN ? AND ?
            """,
            (date_from, date_to),
        )
        adelantos = float(self.cursor.fetchone()[0] or 0)

        self.cursor.execute(
            """
            SELECT COALESCE(SUM(monto), 0)
            FROM pagos
            WHERE DATE(fecha) BETWEEN ? AND ?
            """,
            (date_from, date_to),
        )
        pagos = float(self.cursor.fetchone()[0] or 0)

        total_dia = adelantos + pagos

        self.cursor.execute('SELECT COUNT(*) FROM habitaciones WHERE estado = "ocupada"')
        ocupadas = self.cursor.fetchone()[0]

        self.cursor.execute("SELECT COUNT(*) FROM habitaciones")
        total_hab = self.cursor.fetchone()[0]

        ocupacion = (ocupadas / total_hab * 100) if total_hab > 0 else 0

        try:
            self.kpi_total_value.configure(text=f"S/ {total_dia:.2f}")
            self.kpi_adelantos_value.configure(text=f"S/ {adelantos:.2f}")
            self.kpi_pagos_value.configure(text=f"S/ {pagos:.2f}")
            self.kpi_ocupacion_value.configure(text=f"{ocupacion:.1f}% ({ocupadas}/{total_hab})")
        except Exception:
            pass

        self.cursor.execute(
            """
            SELECT fecha_checkin as fecha, nombre_huesped as nombre, adelanto as monto, 'Adelanto' as tipo
            FROM reservas
            WHERE DATE(fecha_checkin) BETWEEN ? AND ? AND COALESCE(adelanto, 0) > 0
            UNION ALL
            SELECT p.fecha as fecha, r.nombre_huesped as nombre, p.monto as monto, ('Pago ' || p.tipo_pago) as tipo
            FROM pagos p
            JOIN reservas r ON p.reserva_id = r.id
            WHERE DATE(p.fecha) BETWEEN ? AND ?
            ORDER BY fecha DESC
            """,
            (date_from, date_to, date_from, date_to),
        )
        movimientos = self.cursor.fetchall()

        if hasattr(self, "mov_tree"):
            try:
                for item in self.mov_tree.get_children():
                    self.mov_tree.delete(item)
            except Exception:
                pass
            if movimientos:
                for fecha, nombre, monto, tipo in movimientos:
                    f = str(fecha)
                    fecha_only = f.split()[0] if f else ""
                    hora = f.split()[1] if " " in f else "--:--"
                    self.mov_tree.insert("", "end", values=(fecha_only, hora, tipo, str(nombre), f"S/ {float(monto):.2f}"))
            else:
                self.mov_tree.insert("", "end", values=("", "", "Sin datos", "No hay movimientos en el rango", ""))
        elif hasattr(self, "cashier_text"):
            self.cashier_text.delete("1.0", "end")
            self.cashier_text.insert("1.0", f"{'═' * 70}\n")
            self.cashier_text.insert("end", f"  MOVIMIENTOS - {date_from} a {date_to}\n")
            self.cashier_text.insert("end", f"{'═' * 70}\n\n")

            if not movimientos:
                self.cashier_text.insert("end", "  No hay movimientos registrados en el rango.\n")
            else:
                for fecha, nombre, monto, tipo in movimientos:
                    hora = fecha.split()[1] if " " in str(fecha) else "--:--"
                    texto = f"{hora}  |  {tipo:10s}  |  {str(nombre):20s}  |  S/ {float(monto):>8.2f}\n"
                    self.cashier_text.insert("end", texto)

    def export_report_csv(self):
        date_from = self.report_from.get().strip() if hasattr(self, "report_from") else today()
        date_to = self.report_to.get().strip() if hasattr(self, "report_to") else today()

        path = filedialog.asksaveasfilename(
            title="Exportar reporte CSV",
            defaultextension=".csv",
            initialfile=f"reporte_{date_from}_a_{date_to}.csv".replace(":", "-"),
            filetypes=[("CSV", "*.csv")],
        )
        if not path:
            return

        self.cursor.execute(
            """
            SELECT r.id, h.numero, r.nombre_huesped, r.dni, r.telefono,
                   r.fecha_entrada, r.fecha_salida, r.noches, r.precio_total, r.adelanto, r.estado
            FROM reservas r
            JOIN habitaciones h ON r.habitacion_id = h.id
            WHERE DATE(r.fecha_entrada) BETWEEN ? AND ? OR DATE(r.fecha_checkin) BETWEEN ? AND ? OR DATE(r.fecha_checkout) BETWEEN ? AND ?
            ORDER BY r.id DESC
            """,
            (date_from, date_to, date_from, date_to, date_from, date_to),
        )
        reservas = self.cursor.fetchall()

        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(
                [
                    "reserva_id",
                    "habitacion",
                    "nombre",
                    "dni",
                    "telefono",
                    "fecha_entrada",
                    "fecha_salida",
                    "noches",
                    "precio_total",
                    "adelanto",
                    "estado",
                    "consumos",
                    "pagos",
                ]
            )
            for rid, hab, nombre, dni, tel, fe, fs, noches, total, adelanto, estado in reservas:
                self.cursor.execute("SELECT COALESCE(SUM(monto), 0) FROM consumos WHERE reserva_id = ?", (rid,))
                cons = float(self.cursor.fetchone()[0] or 0)
                self.cursor.execute("SELECT COALESCE(SUM(monto), 0) FROM pagos WHERE reserva_id = ?", (rid,))
                pag = float(self.cursor.fetchone()[0] or 0)
                w.writerow([rid, hab, nombre, dni, tel, fe, fs, noches, total, adelanto, estado, f"{cons:.2f}", f"{pag:.2f}"])

        try:
            if os.name == "nt":
                os.startfile(path)
        except Exception:
            pass

    def export_report_html(self):
        date_from = self.report_from.get().strip() if hasattr(self, "report_from") else today()
        date_to = self.report_to.get().strip() if hasattr(self, "report_to") else today()

        path = filedialog.asksaveasfilename(
            title="Exportar reporte HTML",
            defaultextension=".html",
            initialfile=f"reporte_{date_from}_a_{date_to}.html".replace(":", "-"),
            filetypes=[("HTML", "*.html")],
        )
        if not path:
            return

        hotel_nombre = self.db.get_config("hotel_nombre", "HOTEL")
        self.cursor.execute(
            """
            SELECT COALESCE(SUM(adelanto), 0)
            FROM reservas
            WHERE DATE(fecha_checkin) BETWEEN ? AND ?
            """,
            (date_from, date_to),
        )
        adelantos = float(self.cursor.fetchone()[0] or 0)
        self.cursor.execute(
            "SELECT COALESCE(SUM(monto), 0) FROM pagos WHERE DATE(fecha) BETWEEN ? AND ?",
            (date_from, date_to),
        )
        pagos = float(self.cursor.fetchone()[0] or 0)

        self.cursor.execute(
            """
            SELECT p.fecha, r.nombre_huesped, p.tipo_pago, p.monto
            FROM pagos p
            JOIN reservas r ON p.reserva_id = r.id
            WHERE DATE(p.fecha) BETWEEN ? AND ?
            ORDER BY p.fecha DESC
            """,
            (date_from, date_to),
        )
        pagos_rows = self.cursor.fetchall()

        html = f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Reporte {hotel_nombre}</title>
  <style>
    body {{ font-family: Segoe UI, Arial, sans-serif; margin: 24px; }}
    h1 {{ margin: 0 0 8px 0; }}
    .muted {{ color: #555; margin-bottom: 16px; }}
    .cards {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin: 16px 0; }}
    .card {{ border: 1px solid #ddd; border-radius: 10px; padding: 12px; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
    th, td {{ border: 1px solid #ddd; padding: 8px; font-size: 14px; }}
    th {{ background: #f3f4f6; text-align: left; }}
  </style>
</head>
<body>
  <h1>{hotel_nombre} - Reporte</h1>
  <div class="muted">Rango: {date_from} a {date_to}</div>
  <div class="cards">
    <div class="card"><div class="muted">Adelantos</div><div><strong>S/ {adelantos:.2f}</strong></div></div>
    <div class="card"><div class="muted">Pagos</div><div><strong>S/ {pagos:.2f}</strong></div></div>
    <div class="card"><div class="muted">Total</div><div><strong>S/ {(adelantos + pagos):.2f}</strong></div></div>
  </div>
  <h2>Pagos</h2>
  <table>
    <thead><tr><th>Fecha</th><th>Huésped</th><th>Tipo</th><th>Monto</th></tr></thead>
    <tbody>
"""
        for fecha, nombre, tipo, monto in pagos_rows:
            html += f"<tr><td>{fecha}</td><td>{nombre}</td><td>{tipo}</td><td>S/ {float(monto):.2f}</td></tr>\n"
        html += """    </tbody>
  </table>
</body>
</html>
"""
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)

        try:
            if os.name == "nt":
                os.startfile(path)
        except Exception:
            pass
