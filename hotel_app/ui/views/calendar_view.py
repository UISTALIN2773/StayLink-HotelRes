import customtkinter as ctk
import tkinter as tk
from datetime import datetime, timedelta

from ...utils import safe_int
from ..theme import colors, fonts, style_textbox, canvas_bg
from ..widgets import icon_button, surface_frame


class CalendarViewMixin:
    def create_calendar_tab(self):
        tab = self.tabview.tab("📅 Calendario")
        c = colors()

        header = ctk.CTkFrame(tab, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(10, 6))

        ctk.CTkLabel(header, text="📅 Ocupación", font=fonts()["h1"], text_color=c["text"]).pack(side="left")

        controls = ctk.CTkFrame(header, fg_color="transparent")
        controls.pack(side="right")

        self.view_mode = ctk.CTkComboBox(controls, values=["Mensual", "Timeline"], width=100, state="readonly")
        self.view_mode.pack(side="left", padx=6)
        self.view_mode.set("Timeline")
        self.view_mode.bind("<<ComboboxSelected>>", lambda _e: self.refresh_calendar())

        self.cal_year = ctk.CTkEntry(controls, width=70)
        self.cal_year.pack(side="left", padx=6)
        self.cal_year.insert(0, datetime.now().strftime("%Y"))
        
        self.cal_month = ctk.CTkComboBox(controls, values=[f"{m:02d}" for m in range(1, 13)], width=60, state="readonly")
        self.cal_month.pack(side="left", padx=6)
        self.cal_month.set(datetime.now().strftime("%m"))
        
        icon_button(controls, "🔄", self.refresh_calendar).pack(side="left", padx=6)

        body = surface_frame(tab, corner_radius=16)
        body.pack(fill="both", expand=True, padx=10, pady=(6, 10))

        self.calendar_grid = ctk.CTkFrame(body, fg_color="transparent")
        self.calendar_grid.pack(fill="both", expand=True, padx=12, pady=12)

        self.calendar_detail = ctk.CTkTextbox(body, height=120)
        self.calendar_detail.pack(fill="x", padx=12, pady=(0, 12))
        style_textbox(self.calendar_detail)

        self.refresh_calendar()

    def refresh_calendar(self):
        mode = self.view_mode.get() if hasattr(self, "view_mode") else "Mensual"
        year = safe_int(self.cal_year.get(), datetime.now().year)
        month = safe_int(self.cal_month.get(), datetime.now().month)
        
        if mode == "Mensual":
            self._draw_month_grid(year, month)
        else:
            self._draw_timeline(year, month)

    def _draw_month_grid(self, year, month):
        c_theme = colors()
        first = datetime(year, month, 1)
        start_weekday = (first.weekday() + 1) % 7
        if month == 12:
            next_month = datetime(year + 1, 1, 1)
        else:
            next_month = datetime(year, month + 1, 1)
        days = (next_month - first).days

        for w in self.calendar_grid.winfo_children():
            w.destroy()

        weekdays = ["Dom", "Lun", "Mar", "Mié", "Jue", "Vie", "Sáb"]
        for i, d in enumerate(weekdays):
            ctk.CTkLabel(self.calendar_grid, text=d, text_color=c_theme["muted"], font=fonts()["small"]).grid(
                row=0, column=i, padx=4, pady=4
            )

        self.cursor.execute("SELECT id, numero FROM habitaciones")
        total_rooms = len(self.cursor.fetchall())

        occupancy: dict[str, list[tuple[int, str]]] = {}
        self.cursor.execute(
            """
            SELECT r.fecha_entrada, r.fecha_salida, h.numero, r.nombre_huesped
            FROM reservas r
            JOIN habitaciones h ON r.habitacion_id = h.id
            WHERE DATE(r.fecha_salida) >= ? AND DATE(r.fecha_entrada) < ?
            """,
            (f"{year}-{month:02d}-01", next_month.strftime("%Y-%m-%d")),
        )
        for entrada, salida, num, nombre in self.cursor.fetchall():
            try:
                d0 = datetime.strptime(str(entrada).split()[0], "%Y-%m-%d").date()
                d1 = datetime.strptime(str(salida).split()[0], "%Y-%m-%d").date()
            except Exception:
                continue
            day = d0
            while day < d1:
                key = day.strftime("%Y-%m-%d")
                occupancy.setdefault(key, []).append((int(num), str(nombre)))
                day = day + timedelta(days=1)

        def day_color(day_key: str) -> str:
            booked = len(occupancy.get(day_key, []))
            if total_rooms <= 0:
                return c_theme["surface2"]
            ratio = booked / total_rooms
            if ratio == 0:
                return c_theme["success"]
            if ratio < 0.34:
                return c_theme["accent"]
            if ratio < 0.67:
                return c_theme["warning"]
            return c_theme["danger"]

        def show_day(day_key: str):
            items = occupancy.get(day_key, [])
            self.calendar_detail.delete("1.0", "end")
            self.calendar_detail.insert("end", f"📅 {day_key}\n\n")
            if not items:
                self.calendar_detail.insert("end", "✅ Sin ocupación.\n")
                return
            self.calendar_detail.insert("end", f"🛏️ Ocupación: {len(items)}/{total_rooms}\n\n")
            for num, nombre in sorted(items, key=lambda x: x[0]):
                self.calendar_detail.insert("end", f"  • Hab {num} - {nombre}\n")

        r = 1
        ccol = 0
        for _ in range(start_weekday):
            ctk.CTkLabel(self.calendar_grid, text="").grid(row=r, column=ccol, padx=4, pady=4)
            ccol += 1

        for d in range(1, days + 1):
            day_key = f"{year}-{month:02d}-{d:02d}"
            b = ctk.CTkButton(
                self.calendar_grid,
                text=str(d),
                fg_color=day_color(day_key),
                hover_color=c_theme["surface2_hover"],
                width=46,
                height=38,
                command=lambda k=day_key: show_day(k),
            )
            b.grid(row=r, column=ccol, padx=4, pady=4, sticky="nsew")
            ccol += 1
            if ccol >= 7:
                ccol = 0
                r += 1

        show_day(f"{year}-{month:02d}-01")

    def _draw_timeline(self, year, month):
        c_theme = colors()
        first = datetime(year, month, 1)
        next_month = datetime(year + 1, 1, 1) if month == 12 else datetime(year, month + 1, 1)
        days_count = (next_month - first).days

        for w in self.calendar_grid.winfo_children():
            w.destroy()

        self.calendar_grid.grid_rowconfigure(0, weight=1)
        self.calendar_grid.grid_columnconfigure(0, weight=1)

        container = ctk.CTkFrame(self.calendar_grid, fg_color="transparent")
        container.grid(row=0, column=0, sticky="nsew")
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        canvas = tk.Canvas(container, bg=canvas_bg(), highlightthickness=0)
        v_scroll = ctk.CTkScrollbar(container, orientation="vertical", command=canvas.yview)
        h_scroll = ctk.CTkScrollbar(container, orientation="horizontal", command=canvas.xview)
        canvas.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        canvas.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        self.cursor.execute("SELECT id, numero, tipo FROM habitaciones ORDER BY numero")
        rooms = self.cursor.fetchall()
        room_by_id = {rid: (str(num), str(tipo)) for rid, num, tipo in rooms}

        self.cursor.execute(
            """
            SELECT r.id, r.habitacion_id, r.fecha_entrada, r.fecha_salida, r.nombre_huesped, r.estado
            FROM reservas r
            WHERE DATE(r.fecha_salida) > ? AND DATE(r.fecha_entrada) < ?
            """,
            (f"{year}-{month:02d}-01", next_month.strftime("%Y-%m-%d")),
        )
        reservations = self.cursor.fetchall()

        cell_w = 40
        cell_h = 30
        header_h = 40
        room_col_w = 90

        total_w = room_col_w + (days_count * cell_w) + 20
        total_h = header_h + (len(rooms) * cell_h) + 20
        canvas.configure(scrollregion=(0, 0, total_w, total_h))

        canvas.create_rectangle(0, 0, total_w, header_h, fill=c_theme["surface2"], outline="")
        canvas.create_text(
            room_col_w / 2,
            header_h / 2,
            text="Hab",
            fill=c_theme["text"],
            font=("Segoe UI", 10, "bold"),
        )

        for d in range(1, days_count + 1):
            x = room_col_w + (d - 1) * cell_w
            canvas.create_text(
                x + cell_w / 2,
                header_h / 2,
                text=str(d),
                fill=c_theme["text"],
                font=("Segoe UI", 9),
            )
            canvas.create_line(x, 0, x, total_h, fill=c_theme["border"], width=1)

        y = header_h
        room_y_map: dict[int, int] = {}
        for rid, num, tipo in rooms:
            room_y_map[int(rid)] = y
            canvas.create_text(
                10,
                y + cell_h / 2,
                text=str(num),
                anchor="w",
                fill=c_theme["text"],
                font=("Segoe UI", 10, "bold"),
            )
            canvas.create_text(
                44,
                y + cell_h / 2,
                text=f"({str(tipo)[:3]})",
                anchor="w",
                fill=c_theme["muted"],
                font=("Segoe UI", 8),
            )
            canvas.create_line(0, y + cell_h, total_w, y + cell_h, fill=c_theme["border"], width=1)
            y += cell_h

        item_meta: dict[int, dict[str, str]] = {}
        selected_item: list[int | None] = [None]

        def status_color(status: str) -> str:
            if status == "activa":
                return c_theme["accent"]
            if status == "finalizada":
                return c_theme["success"]
            return c_theme["muted"]

        def show_reserva(meta: dict[str, str]):
            self.calendar_detail.delete("1.0", "end")
            self.calendar_detail.insert("end", f"Reserva #{meta['reserva_id']}\n")
            self.calendar_detail.insert("end", f"Habitación: {meta['habitacion']}\n")
            self.calendar_detail.insert("end", f"Huésped: {meta['huesped']}\n")
            self.calendar_detail.insert("end", f"Entrada: {meta['entrada']}\n")
            self.calendar_detail.insert("end", f"Salida: {meta['salida']}\n")
            self.calendar_detail.insert("end", f"Estado: {meta['estado']}\n")

        def on_click(event):
            x = canvas.canvasx(event.x)
            y_ = canvas.canvasy(event.y)
            found = canvas.find_overlapping(x, y_, x, y_)
            chosen = next((itm for itm in reversed(found) if itm in item_meta), None)
            if chosen is None:
                return
            if selected_item[0] is not None and selected_item[0] in item_meta:
                try:
                    canvas.itemconfigure(selected_item[0], outline="")
                except Exception:
                    pass
            selected_item[0] = int(chosen)
            try:
                canvas.itemconfigure(selected_item[0], outline=c_theme["text"])
            except Exception:
                pass
            show_reserva(item_meta[int(chosen)])

        canvas.bind("<Button-1>", on_click)

        month_start = datetime(year, month, 1)
        for reserva_id, habitacion_id, start, end, guest, status in reservations:
            hid = int(habitacion_id)
            if hid not in room_y_map:
                continue
            try:
                d_start = datetime.strptime(str(start).split()[0], "%Y-%m-%d")
                d_end = datetime.strptime(str(end).split()[0], "%Y-%m-%d")
            except Exception:
                continue

            eff_start = max(d_start, month_start)
            eff_end = min(d_end, next_month)
            if eff_end <= eff_start:
                continue

            start_idx = (eff_start - month_start).days
            duration = (eff_end - eff_start).days
            if duration <= 0:
                continue

            x0 = room_col_w + start_idx * cell_w + 2
            x1 = x0 + duration * cell_w - 4
            y0 = room_y_map[hid] + 4
            y1 = y0 + cell_h - 8

            room_num, room_tipo = room_by_id.get(hid, ("—", ""))
            rect = canvas.create_rectangle(x0, y0, x1, y1, fill=status_color(str(status)), outline="")
            label = str(guest).split()[0] if str(guest).strip() else "—"
            canvas.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=label, fill="#FFFFFF", font=("Segoe UI", 8))

            item_meta[int(rect)] = {
                "reserva_id": str(reserva_id),
                "habitacion": f"{room_num} {room_tipo}".strip(),
                "huesped": str(guest),
                "entrada": str(start),
                "salida": str(end),
                "estado": str(status),
            }

        self.calendar_detail.delete("1.0", "end")
        self.calendar_detail.insert("end", f"Timeline {year}-{month:02d}\n")
        self.calendar_detail.insert("end", "Clic en una barra para ver detalles.\n")
