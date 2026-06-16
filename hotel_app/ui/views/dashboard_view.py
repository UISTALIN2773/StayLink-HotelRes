import customtkinter as ctk
import tkinter as tk
from datetime import datetime

from ...constants import ROOM_STATES
from ...utils import today
from ..theme import canvas_bg, colors, fonts, style_textbox
from ..widgets import stat_card, surface_frame


class DashboardViewMixin:
    def create_dashboard_tab(self):
        tab = self.tabview.tab("🏠 Dashboard")

        c = colors()
        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=10, pady=(10, 6))

        self.dashboard_cards = {}

        for key, title, icon in (
            ("ocupacion", "Ocupación", "🛏️"),
            ("ingresos_hoy", "Ingresos hoy", "💰"),
            ("checkins_hoy", "Check-ins hoy", "✅"),
            ("checkouts_hoy", "Check-outs hoy", "🚪"),
        ):
            f, value = stat_card(top, title, icon)
            f.pack(side="left", fill="x", expand=True, padx=6)
            self.dashboard_cards[key] = value

        mid = ctk.CTkFrame(tab, fg_color="transparent")
        mid.pack(fill="both", expand=True, padx=10, pady=(6, 10))

        mid.grid_columnconfigure(0, weight=1)
        mid.grid_columnconfigure(1, weight=1)
        mid.grid_rowconfigure(0, weight=1)

        alerts = surface_frame(mid, corner_radius=16)
        alerts.grid(row=0, column=0, sticky="nsew", padx=(0, 6), pady=0)
        ctk.CTkLabel(alerts, text="🔔 Alertas del día", font=fonts()["h2"], text_color=c["text"]).pack(
            anchor="w", padx=12, pady=(10, 6)
        )
        self.alerts_text = ctk.CTkTextbox(alerts, height=220)
        self.alerts_text.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        style_textbox(self.alerts_text)

        charts = surface_frame(mid, corner_radius=16)
        charts.grid(row=0, column=1, sticky="nsew", padx=(6, 0), pady=0)
        ctk.CTkLabel(charts, text="📈 Ocupación y ventas", font=fonts()["h2"], text_color=c["text"]).pack(
            anchor="w", padx=12, pady=(10, 6)
        )

        chart_wrap = ctk.CTkFrame(charts, fg_color="transparent")
        chart_wrap.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        chart_wrap.grid_columnconfigure(0, weight=1)
        chart_wrap.grid_columnconfigure(1, weight=1)
        chart_wrap.grid_rowconfigure(0, weight=1)

        self.pie_canvas = tk.Canvas(chart_wrap, height=180, highlightthickness=0, bg=canvas_bg())
        self.pie_canvas.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.bar_canvas = tk.Canvas(chart_wrap, height=180, highlightthickness=0, bg=canvas_bg())
        self.bar_canvas.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        self.refresh_dashboard()

    def refresh_dashboard(self):
        hoy = today()

        self.cursor.execute("SELECT COUNT(*) FROM habitaciones")
        total_hab = self.cursor.fetchone()[0] or 0
        self.cursor.execute("SELECT COUNT(*) FROM habitaciones WHERE estado = 'ocupada'")
        ocupadas = self.cursor.fetchone()[0] or 0

        ocupacion_pct = (ocupadas / total_hab * 100) if total_hab else 0.0
        self.dashboard_cards["ocupacion"].configure(text=f"{ocupacion_pct:.1f}% ({ocupadas}/{total_hab})")

        self.cursor.execute("SELECT COUNT(*) FROM reservas WHERE DATE(fecha_checkin) = ?", (hoy,))
        checkins = self.cursor.fetchone()[0] or 0
        self.cursor.execute("SELECT COUNT(*) FROM reservas WHERE DATE(fecha_checkout) = ? AND estado = 'finalizada'", (hoy,))
        checkouts = self.cursor.fetchone()[0] or 0

        self.dashboard_cards["checkins_hoy"].configure(text=str(checkins))
        self.dashboard_cards["checkouts_hoy"].configure(text=str(checkouts))

        self.cursor.execute("SELECT COALESCE(SUM(adelanto), 0) FROM reservas WHERE DATE(fecha_checkin) = ?", (hoy,))
        adelantos = float(self.cursor.fetchone()[0] or 0)
        self.cursor.execute("SELECT COALESCE(SUM(monto), 0) FROM pagos WHERE DATE(fecha) = ?", (hoy,))
        pagos = float(self.cursor.fetchone()[0] or 0)
        self.dashboard_cards["ingresos_hoy"].configure(text=f"S/ {(adelantos + pagos):.2f}")

        self.alerts_text.delete("1.0", "end")
        self.alerts_text.insert("end", f"📅 Hoy: {hoy}\n\n")

        self.cursor.execute(
            """
            SELECT h.numero, r.nombre_huesped, r.dni, r.telefono, DATE(r.fecha_salida) as salida
            FROM reservas r
            JOIN habitaciones h ON r.habitacion_id = h.id
            WHERE r.estado = 'activa' AND DATE(r.fecha_salida) BETWEEN ? AND DATE(?, '+2 day')
            ORDER BY salida, h.numero
            """,
            (hoy, hoy),
        )
        due = self.cursor.fetchall()
        if due:
            self.alerts_text.insert("end", "🚪 Check-outs próximos (0–2 días):\n")
            for num, nombre, dni, _tel, salida in due:
                tag = "HOY" if str(salida) == hoy else str(salida)
                self.alerts_text.insert("end", f"  • [{tag}] Hab {num} - {nombre} (DNI {dni})\n")
            self.alerts_text.insert("end", "\n")
        else:
            self.alerts_text.insert("end", "✅ No hay check-outs próximos.\n\n")

        self._draw_occupancy_pie(int(ocupadas), int(total_hab))
        self._draw_monthly_bars()

    def _draw_occupancy_pie(self, ocupadas: int, total: int):
        c_theme = colors()
        c = self.pie_canvas
        c.delete("all")
        w = max(1, c.winfo_width())
        h = max(1, c.winfo_height())
        bg = canvas_bg()
        c.configure(bg=bg)

        size = min(w, h) - 20
        x0 = (w - size) // 2
        y0 = (h - size) // 2
        x1 = x0 + size
        y1 = y0 + size

        if total <= 0:
            c.create_text(w // 2, h // 2, text="Sin datos", fill=c_theme["muted"], font=("Segoe UI", 11, "bold"))
            return

        free = max(0, total - ocupadas)
        ocup_angle = (ocupadas / total) * 360
        c.create_oval(x0, y0, x1, y1, fill=c_theme["surface2"], outline="")
        c.create_arc(x0, y0, x1, y1, start=90, extent=-ocup_angle, fill=ROOM_STATES["ocupada"]["color"], outline="")
        c.create_arc(
            x0,
            y0,
            x1,
            y1,
            start=90 - ocup_angle,
            extent=-(360 - ocup_angle),
            fill=ROOM_STATES["disponible"]["color"],
            outline="",
        )

        inner = int(size * 0.60)
        ix0 = (w - inner) // 2
        iy0 = (h - inner) // 2
        ix1 = ix0 + inner
        iy1 = iy0 + inner
        c.create_oval(ix0, iy0, ix1, iy1, fill=bg, outline="")

        pct = (ocupadas / total) * 100
        c.create_text(w // 2, h // 2 - 8, text=f"{pct:.0f}%", fill=c_theme["text"], font=("Segoe UI", 18, "bold"))
        c.create_text(
            w // 2,
            h // 2 + 16,
            text=f"{ocupadas} ocupadas / {free} libres",
            fill=c_theme["muted"],
            font=("Segoe UI", 9),
        )

    def _draw_monthly_bars(self):
        c_theme = colors()
        c = self.bar_canvas
        c.delete("all")
        w = max(1, c.winfo_width())
        h = max(1, c.winfo_height())
        bg = canvas_bg()
        c.configure(bg=bg)

        year = datetime.now().strftime("%Y")
        self.cursor.execute(
            """
            SELECT substr(fecha, 1, 7) as ym, SUM(monto)
            FROM pagos
            WHERE substr(fecha, 1, 4) = ?
            GROUP BY ym
            ORDER BY ym
            """,
            (year,),
        )
        rows = self.cursor.fetchall()
        by_month = {m: float(v or 0) for m, v in rows}
        values: list[float] = []
        labels: list[str] = []
        for m in range(1, 13):
            ym = f"{year}-{m:02d}"
            labels.append(ym[-2:])
            values.append(by_month.get(ym, 0.0))

        max_v = max(values) if values else 0.0
        pad = 16
        bar_w = max(10, int((w - pad * 2) / 12) - 4)
        base_y = h - 28

        c.create_text(pad, 12, text=f"Ventas {year}", anchor="w", fill=c_theme["muted"], font=("Segoe UI", 10, "bold"))
        for i, v in enumerate(values):
            x = pad + i * (bar_w + 4)
            bar_h = 0 if max_v == 0 else int((v / max_v) * (h - 60))
            c.create_rectangle(x, base_y - bar_h, x + bar_w, base_y, fill=c_theme["accent"], outline="")
            c.create_text(x + bar_w // 2, base_y + 12, text=labels[i], fill=c_theme["muted"], font=("Segoe UI", 8))

        if max_v == 0:
            c.create_text(
                w // 2, h // 2, text="Sin ventas registradas", fill=c_theme["muted"], font=("Segoe UI", 10, "bold")
            )
