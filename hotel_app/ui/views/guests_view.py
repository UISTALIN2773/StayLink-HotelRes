import customtkinter as ctk
from tkinter import messagebox, ttk
from datetime import datetime, timedelta

from ...utils import safe_int
from ..theme import colors, fonts, style_tabview
from ..widgets import icon_button, primary_button, secondary_button, surface_frame


class GuestsViewMixin:
    def create_guests_tab(self):
        tab = self.tabview.tab("👥 Huéspedes")
        c = colors()

        header = ctk.CTkFrame(tab, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(10, 6))
        ctk.CTkLabel(header, text="👥 Huéspedes", font=fonts()["h1"], text_color=c["text"]).pack(side="left")

        self.guest_search = ctk.CTkEntry(header, width=260, placeholder_text="Buscar por nombre/DNI/teléfono")
        self.guest_search.pack(side="right", padx=6)
        self.guest_search.bind("<KeyRelease>", lambda _e: self.refresh_guests_list())

        container = surface_frame(tab, corner_radius=16)
        container.pack(fill="both", expand=True, padx=10, pady=(6, 10))

        self.guests_tabs = ctk.CTkTabview(container)
        self.guests_tabs.pack(fill="both", expand=True, padx=12, pady=12)
        self.guests_tabs.add("Activos")
        self.guests_tabs.add("Historial")
        self.guests_tabs.add("VIP / Lista negra")
        style_tabview(self.guests_tabs)

        act = self.guests_tabs.tab("Activos")
        hist = self.guests_tabs.tab("Historial")
        flags = self.guests_tabs.tab("VIP / Lista negra")

        act_frame = ctk.CTkFrame(act)
        act_frame.pack(fill="both", expand=True, padx=8, pady=8)
        cols = ("Reserva", "Hab", "Nombre", "DNI", "Teléfono", "Entrada", "Salida")
        self.active_tree = ttk.Treeview(act_frame, columns=cols, show="tree headings", height=14)
        for col in cols:
            self.active_tree.heading(col, text=col)
            self.active_tree.column(col, width=120)
        self.active_tree.pack(fill="both", expand=True)

        self.active_empty = ctk.CTkFrame(act_frame, fg_color="transparent")
        ctk.CTkLabel(self.active_empty, text="👤", font=ctk.CTkFont(size=40, weight="bold"), text_color=c["muted"]).pack(
            pady=(0, 8)
        )
        ctk.CTkLabel(self.active_empty, text="Sin huéspedes activos", font=fonts()["h2"], text_color=c["text"]).pack()
        ctk.CTkLabel(
            self.active_empty,
            text="Cuando haya check-ins, aparecerán aquí.",
            font=fonts()["small"],
            text_color=c["muted"],
        ).pack(pady=(6, 0))
        self.active_empty.place_forget()

        act_btns = ctk.CTkFrame(act, fg_color="transparent")
        act_btns.pack(fill="x", padx=8, pady=(0, 10))
        primary_button(act_btns, "➕ Noches", self._extend_stay_dialog).pack(side="left", padx=6)
        icon_button(act_btns, "🔄", self.refresh_guests_list).pack(side="left", padx=6)

        hist_frame = ctk.CTkFrame(hist)
        hist_frame.pack(fill="both", expand=True, padx=8, pady=8)
        hcols = ("Reserva", "Hab", "Nombre", "DNI", "Entrada", "Salida", "Total", "Estado")
        self.history_tree = ttk.Treeview(hist_frame, columns=hcols, show="tree headings", height=14)
        for col in hcols:
            self.history_tree.heading(col, text=col)
            self.history_tree.column(col, width=120)
        self.history_tree.pack(fill="both", expand=True)

        self.history_empty = ctk.CTkFrame(hist_frame, fg_color="transparent")
        ctk.CTkLabel(self.history_empty, text="📚", font=ctk.CTkFont(size=40, weight="bold"), text_color=c["muted"]).pack(
            pady=(0, 8)
        )
        ctk.CTkLabel(self.history_empty, text="Historial vacío", font=fonts()["h2"], text_color=c["text"]).pack()
        ctk.CTkLabel(
            self.history_empty,
            text="Todavía no hay reservas finalizadas en el rango mostrado.",
            font=fonts()["small"],
            text_color=c["muted"],
        ).pack(pady=(6, 0))
        self.history_empty.place_forget()

        f_frame = ctk.CTkFrame(flags)
        f_frame.pack(fill="both", expand=True, padx=8, pady=8)
        fcols = ("DNI", "Nombre", "Teléfono", "VIP", "Blacklist")
        self.flags_tree = ttk.Treeview(f_frame, columns=fcols, show="tree headings", height=14)
        for col in fcols:
            self.flags_tree.heading(col, text=col)
            self.flags_tree.column(col, width=130)
        self.flags_tree.pack(fill="both", expand=True)

        self.flags_empty = ctk.CTkFrame(f_frame, fg_color="transparent")
        ctk.CTkLabel(self.flags_empty, text="⭐", font=ctk.CTkFont(size=40, weight="bold"), text_color=c["muted"]).pack(
            pady=(0, 8)
        )
        ctk.CTkLabel(self.flags_empty, text="Sin marcados", font=fonts()["h2"], text_color=c["text"]).pack()
        ctk.CTkLabel(
            self.flags_empty,
            text="Aquí verás VIP y Lista negra.",
            font=fonts()["small"],
            text_color=c["muted"],
        ).pack(pady=(6, 0))
        self.flags_empty.place_forget()

        f_btns = ctk.CTkFrame(flags, fg_color="transparent")
        f_btns.pack(fill="x", padx=8, pady=(0, 10))
        secondary_button(f_btns, "⭐ Toggle VIP", lambda: self._toggle_guest_flag("vip")).pack(side="left", padx=6)
        secondary_button(f_btns, "⛔ Toggle Lista negra", lambda: self._toggle_guest_flag("blacklist")).pack(side="left", padx=6)
        icon_button(f_btns, "🔄", self.refresh_guests_list).pack(side="left", padx=6)

        self.refresh_guests_list()

    def refresh_guests_list(self):
        search = (self.guest_search.get() if hasattr(self, "guest_search") else "").strip().lower()
        s = f"%{search}%"
        where = ""
        params: list[str] = []
        if search:
            where = " AND (LOWER(r.nombre_huesped) LIKE ? OR r.dni LIKE ? OR r.telefono LIKE ?)"
            params = [s, s, s]

        for item in self.active_tree.get_children():
            self.active_tree.delete(item)
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        for item in self.flags_tree.get_children():
            self.flags_tree.delete(item)

        self.cursor.execute(
            f"""
            SELECT r.id, h.numero, r.nombre_huesped, r.dni, r.telefono, r.fecha_entrada, r.fecha_salida
            FROM reservas r
            JOIN habitaciones h ON r.habitacion_id = h.id
            WHERE r.estado = 'activa' {where}
            ORDER BY h.numero
            """,
            tuple(params),
        )
        active = self.cursor.fetchall()
        for rid, num, nombre, dni, tel, entrada, salida in active:
            self.active_tree.insert(
                "",
                "end",
                values=(rid, num, nombre, dni, tel, str(entrada).split()[0], str(salida).split()[0]),
            )
            if dni:
                self.cursor.execute(
                    "INSERT OR IGNORE INTO huespedes (dni, nombre, telefono) VALUES (?, ?, ?)", (dni, nombre, tel)
                )

        self.cursor.execute(
            f"""
            SELECT r.id, h.numero, r.nombre_huesped, r.dni, r.fecha_entrada, r.fecha_salida, r.precio_total, r.estado
            FROM reservas r
            JOIN habitaciones h ON r.habitacion_id = h.id
            WHERE r.estado != 'activa' {where}
            ORDER BY r.id DESC
            LIMIT 300
            """,
            tuple(params),
        )
        hist = self.cursor.fetchall()
        for rid, num, nombre, dni, entrada, salida, total, estado in hist:
            self.history_tree.insert(
                "",
                "end",
                values=(
                    rid,
                    num,
                    nombre,
                    dni,
                    str(entrada).split()[0],
                    str(salida).split()[0],
                    f"S/ {float(total):.2f}",
                    estado,
                ),
            )
            if dni:
                self.cursor.execute("INSERT OR IGNORE INTO huespedes (dni, nombre, telefono) VALUES (?, ?, ?)", (dni, nombre, ""))

        self.db.commit()

        if search:
            self.cursor.execute(
                """
                SELECT dni, nombre, telefono, vip, blacklist
                FROM huespedes
                WHERE (vip = 1 OR blacklist = 1) AND (LOWER(nombre) LIKE ? OR dni LIKE ? OR telefono LIKE ?)
                ORDER BY nombre
                """,
                (s, s, s),
            )
        else:
            self.cursor.execute(
                """
                SELECT dni, nombre, telefono, vip, blacklist
                FROM huespedes
                WHERE vip = 1 OR blacklist = 1
                ORDER BY nombre
                """
            )
        flagged = self.cursor.fetchall()
        for dni, nombre, tel, vip, bl in flagged:
            self.flags_tree.insert("", "end", values=(dni, nombre, tel, "Sí" if vip else "No", "Sí" if bl else "No"))

        try:
            if len(active) == 0:
                self.active_empty.place(relx=0.5, rely=0.5, anchor="center")
            else:
                self.active_empty.place_forget()
        except Exception:
            pass
        try:
            if len(hist) == 0:
                self.history_empty.place(relx=0.5, rely=0.5, anchor="center")
            else:
                self.history_empty.place_forget()
        except Exception:
            pass
        try:
            if len(flagged) == 0:
                self.flags_empty.place(relx=0.5, rely=0.5, anchor="center")
            else:
                self.flags_empty.place_forget()
        except Exception:
            pass

    def _extend_stay_dialog(self):
        sel = self.active_tree.selection() if hasattr(self, "active_tree") else ()
        if not sel:
            messagebox.showwarning("Aviso", "Seleccione un huésped activo.")
            return
        rid = int(self.active_tree.item(sel[0])["values"][0])

        w = ctk.CTkToplevel(self.root)
        w.title("Extender estadía")
        w.geometry("420x260")
        w.transient(self.root)
        w.grab_set()

        box = ctk.CTkFrame(w, fg_color="transparent")
        box.pack(fill="both", expand=True, padx=12, pady=12)

        ctk.CTkLabel(box, text=f"Reserva #{rid}", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(6, 10))
        extra = ctk.CTkEntry(box, placeholder_text="Noches adicionales")
        extra.pack(fill="x", pady=6)
        extra.insert(0, "1")

        def apply():
            add = safe_int(extra.get(), 0)
            if add <= 0:
                messagebox.showerror("Error", "Ingrese un número válido de noches.")
                return
            self.cursor.execute(
                """
                SELECT r.noches, r.fecha_salida, h.precio
                FROM reservas r
                JOIN habitaciones h ON r.habitacion_id = h.id
                WHERE r.id = ? AND r.estado = 'activa'
                """,
                (rid,),
            )
            row = self.cursor.fetchone()
            if not row:
                messagebox.showerror("Error", "La reserva ya no está activa.")
                w.destroy()
                return
            noches, fecha_salida, precio_noche = row
            try:
                base_date = datetime.strptime(str(fecha_salida).split()[0], "%Y-%m-%d")
            except Exception:
                base_date = datetime.now()
            new_noches = int(noches) + add
            new_salida = (base_date + timedelta(days=add)).strftime("%Y-%m-%d")
            new_total = float(precio_noche) * new_noches

            self.cursor.execute(
                "UPDATE reservas SET noches = ?, fecha_salida = ?, precio_total = ? WHERE id = ?",
                (new_noches, new_salida, new_total, rid),
            )
            self.db.commit()
            w.destroy()
            self.refresh_guests_list()
            self.refresh_checkout_list()
            self.refresh_dashboard()

        ctk.CTkButton(box, text="Aplicar", height=40, command=apply).pack(pady=12)

    def _toggle_guest_flag(self, flag: str):
        if self.session.role != "admin":
            messagebox.showwarning("Acceso", "Solo el administrador puede cambiar VIP/Lista negra.")
            return
        sel = self.flags_tree.selection() if hasattr(self, "flags_tree") else ()
        if not sel:
            messagebox.showwarning("Aviso", "Seleccione un huésped en la tabla.")
            return
        dni = str(self.flags_tree.item(sel[0])["values"][0]).strip()
        if not dni:
            return
        if flag not in ("vip", "blacklist"):
            return
        self.cursor.execute(f"SELECT {flag} FROM huespedes WHERE dni = ?", (dni,))
        row = self.cursor.fetchone()
        current = int(row[0]) if row else 0
        new = 0 if current else 1
        self.cursor.execute(
            f"INSERT INTO huespedes (dni, {flag}) VALUES (?, ?) ON CONFLICT(dni) DO UPDATE SET {flag} = excluded.{flag}",
            (dni, new),
        )
        self.db.commit()
        self.refresh_guests_list()
