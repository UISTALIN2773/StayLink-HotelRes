import customtkinter as ctk
import sqlite3
from tkinter import messagebox

from ...constants import ROOM_STATES
from ...utils import now_ts, safe_float, safe_int
from ..theme import colors, fonts, style_textbox
from ..widgets import confirm_destructive, icon_button, primary_button, secondary_button, surface2_frame, surface_frame


class RoomsViewMixin:
    def create_rooms_tab(self):
        tab = self.tabview.tab("🛏️ Habitaciones")
        c = colors()

        header = ctk.CTkFrame(tab, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(10, 6))
        ctk.CTkLabel(header, text="🛏️ Habitaciones", font=fonts()["h1"], text_color=c["text"]).pack(side="left")
        self.rooms_stats_label = ctk.CTkLabel(header, text="", font=fonts()["small"], text_color=c["muted"])
        self.rooms_stats_label.pack(side="left", padx=(10, 0))

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.pack(side="right")

        self.room_search = ctk.CTkEntry(actions, width=220, placeholder_text="Buscar (número/tipo/nota)")
        self.room_search.pack(side="left", padx=6)
        self.room_search.bind("<KeyRelease>", lambda _e: self.refresh_rooms_list())

        self.room_state_filter = ctk.CTkComboBox(
            actions,
            values=["Todos"] + [ROOM_STATES[k]["label"] for k in ROOM_STATES],
            width=160,
            state="readonly",
        )
        self.room_state_filter.pack(side="left", padx=6)
        self.room_state_filter.set("Todos")
        self.room_state_filter.bind("<<ComboboxSelected>>", lambda _e: self.refresh_rooms_list())

        icon_button(actions, "🔄", self.refresh_rooms_list).pack(side="left", padx=6)
        icon_button(actions, "➕", self._room_add_dialog).pack(side="left", padx=6)
        icon_button(actions, "🗑️", self._room_delete_selected).pack(side="left", padx=6)

        body = surface_frame(tab, corner_radius=16)
        body.pack(fill="both", expand=True, padx=10, pady=(6, 10))
        body.grid_columnconfigure(0, weight=2)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        self.rooms_grid = ctk.CTkScrollableFrame(body, corner_radius=12, fg_color="transparent")
        self.rooms_grid.grid(row=0, column=0, sticky="nsew", padx=(12, 6), pady=12)

        self.rooms_empty = ctk.CTkFrame(self.rooms_grid, fg_color="transparent")
        ctk.CTkLabel(self.rooms_empty, text="🧹", font=ctk.CTkFont(size=44, weight="bold"), text_color=c["muted"]).pack(
            pady=(0, 8)
        )
        self.rooms_empty_title = ctk.CTkLabel(self.rooms_empty, text="", font=fonts()["h2"], text_color=c["text"])
        self.rooms_empty_title.pack()
        self.rooms_empty_sub = ctk.CTkLabel(self.rooms_empty, text="", font=fonts()["small"], text_color=c["muted"])
        self.rooms_empty_sub.pack(pady=(6, 0))
        self.rooms_empty.place_forget()

        self.room_detail = surface2_frame(body, corner_radius=12)
        self.room_detail.grid(row=0, column=1, sticky="nsew", padx=(6, 12), pady=12)

        self.selected_room_id = None
        self.room_detail_title = ctk.CTkLabel(
            self.room_detail, text="Seleccione una habitación", font=fonts()["h2"], text_color=c["text"]
        )
        self.room_detail_title.pack(anchor="w", padx=12, pady=(12, 6))

        self.room_detail_meta = ctk.CTkLabel(self.room_detail, text="", text_color=c["muted"], font=fonts()["small"])
        self.room_detail_meta.pack(anchor="w", padx=12, pady=(0, 10))

        form = ctk.CTkFrame(self.room_detail, fg_color="transparent")
        form.pack(fill="x", padx=12, pady=(0, 8))

        ctk.CTkLabel(form, text="Estado:", width=90, anchor="w").grid(row=0, column=0, sticky="w", pady=6)
        self.room_state_edit = ctk.CTkComboBox(form, values=[ROOM_STATES[k]["label"] for k in ROOM_STATES], state="readonly")
        self.room_state_edit.grid(row=0, column=1, sticky="ew", pady=6, padx=(8, 0))

        ctk.CTkLabel(form, text="Tipo:", width=90, anchor="w").grid(row=1, column=0, sticky="w", pady=6)
        self.room_type_edit = ctk.CTkEntry(form)
        self.room_type_edit.grid(row=1, column=1, sticky="ew", pady=6, padx=(8, 0))

        ctk.CTkLabel(form, text="Precio:", width=90, anchor="w").grid(row=2, column=0, sticky="w", pady=6)
        self.room_price_edit = ctk.CTkEntry(form)
        self.room_price_edit.grid(row=2, column=1, sticky="ew", pady=6, padx=(8, 0))

        form.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(self.room_detail, text="Notas / Observaciones:", text_color=c["muted"], font=fonts()["small"]).pack(
            anchor="w", padx=12, pady=(8, 4)
        )
        self.room_notes = ctk.CTkTextbox(self.room_detail, height=120)
        self.room_notes.pack(fill="x", padx=12, pady=(0, 10))
        style_textbox(self.room_notes)

        btns = ctk.CTkFrame(self.room_detail, fg_color="transparent")
        btns.pack(fill="x", padx=12, pady=(0, 10))
        primary_button(btns, "Guardar cambios", self._room_save_selected).pack(side="left", padx=(0, 8))
        secondary_button(btns, "🧹 Registrar limpieza", self._room_log_cleaning).pack(side="left")

        ctk.CTkLabel(self.room_detail, text="Carga rápida:", text_color=c["muted"], font=fonts()["small"]).pack(
            anchor="w", padx=12, pady=(8, 4)
        )
        rs_frame = ctk.CTkFrame(self.room_detail, fg_color="transparent")
        rs_frame.pack(fill="x", padx=12, pady=(0, 10))

        self.room_service_products: dict[str, dict[str, object]] = {}
        self.product_combo = ctk.CTkComboBox(rs_frame, width=200, state="readonly", values=[], command=lambda _v=None: self._sync_room_service_meta())
        self.product_combo.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.product_qty = ctk.CTkEntry(rs_frame, width=60, placeholder_text="Cant.")
        self.product_qty.pack(side="left", padx=(0, 6))
        self.product_qty.insert(0, "1")

        self.product_meta = ctk.CTkLabel(rs_frame, text="", text_color=c["muted"], font=fonts()["small"])
        self.product_meta.pack(side="left", padx=(0, 8))

        icon_button(rs_frame, "🛒", self._add_consumo, width=46).pack(side="left")

        self._load_room_service_products()

        ctk.CTkLabel(self.room_detail, text="Registro:", text_color=c["muted"], font=fonts()["small"]).pack(
            anchor="w", padx=12, pady=(6, 4)
        )
        self.room_log = ctk.CTkTextbox(self.room_detail, height=140)
        self.room_log.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        style_textbox(self.room_log)

        self.refresh_rooms_list()

    def refresh_rooms_list(self):
        palette = colors()
        try:
            self.cursor.execute("SELECT estado, COUNT(*) FROM habitaciones GROUP BY estado")
            counts = {k: int(v) for k, v in self.cursor.fetchall()}
            text = " | ".join(
                [
                    f"Disp {counts.get('disponible', 0)}",
                    f"Ocup {counts.get('ocupada', 0)}",
                    f"Limp {counts.get('limpieza', 0)}",
                    f"Mant {counts.get('mantenimiento', 0)}",
                ]
            )
            if hasattr(self, "rooms_stats_label"):
                self.rooms_stats_label.configure(text=text)
        except Exception:
            pass
        search = (self.room_search.get() if hasattr(self, "room_search") else "").strip().lower()
        filter_label = self.room_state_filter.get() if hasattr(self, "room_state_filter") else "Todos"
        state_key = None
        if filter_label and filter_label != "Todos":
            for k, v in ROOM_STATES.items():
                if v["label"] == filter_label:
                    state_key = k
                    break

        where = []
        params = []
        if state_key:
            where.append("estado = ?")
            params.append(state_key)
        if search:
            where.append("(LOWER(numero) LIKE ? OR LOWER(tipo) LIKE ? OR LOWER(notas) LIKE ?)")
            s = f"%{search}%"
            params.extend([s, s, s])
        sql = "SELECT id, numero, tipo, precio, estado, notas FROM habitaciones"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY numero"

        self.cursor.execute(sql, tuple(params))
        rooms = self.cursor.fetchall()

        for w in list(self.rooms_grid.winfo_children()):
            if hasattr(self, "rooms_empty") and w == self.rooms_empty:
                continue
            w.destroy()

        try:
            filter_label = self.room_state_filter.get() if hasattr(self, "room_state_filter") else "Todos"
            if not rooms:
                if filter_label == ROOM_STATES.get("limpieza", {}).get("label"):
                    self.rooms_empty_title.configure(text="No hay habitaciones sucias hoy. ¡Buen trabajo!")
                    self.rooms_empty_sub.configure(text="La lista de limpieza se verá aquí cuando haga falta.")
                else:
                    self.rooms_empty_title.configure(text="Sin resultados")
                    self.rooms_empty_sub.configure(text="Pruebe cambiando el filtro o la búsqueda.")
                self.rooms_empty.place(relx=0.5, rely=0.35, anchor="center")
            else:
                self.rooms_empty.place_forget()
        except Exception:
            pass

        cols = 6
        tile_font = ctk.CTkFont(family="Segoe UI", size=13, weight="bold")
        for idx, (rid, num, tipo, precio, estado, _notas) in enumerate(rooms):
            color = ROOM_STATES.get(estado, ROOM_STATES["mantenimiento"])["color"]
            label = ROOM_STATES.get(estado, {"label": estado}).get("label", estado)
            icon = {"disponible": "🟢", "ocupada": "🔴", "limpieza": "🧹", "mantenimiento": "🛠️"}.get(estado, "🏷️")
            text_color = "#08121F" if estado == "limpieza" else "#FFFFFF"
            text = f"{icon} {num}\n{tipo}\nS/ {float(precio):.2f}\n{label}"
            b = ctk.CTkButton(
                self.rooms_grid,
                text=text,
                width=140,
                height=92,
                fg_color=color,
                hover_color=palette["surface2_hover"],
                text_color=text_color,
                font=tile_font,
                corner_radius=16,
                border_width=1,
                border_color=palette["border"],
                command=lambda r=rid: self._room_select(r),
            )
            r = idx // cols
            col = idx % cols
            b.grid(row=r, column=col, padx=8, pady=8, sticky="nsew")

        for c in range(cols):
            self.rooms_grid.grid_columnconfigure(c, weight=1)

        if self.selected_room_id:
            self._room_select(self.selected_room_id, silent=True)

    def _room_select(self, room_id: int, silent: bool = False):
        self.selected_room_id = room_id
        self.cursor.execute(
            "SELECT id, numero, tipo, precio, estado, notas FROM habitaciones WHERE id = ?",
            (room_id,),
        )
        row = self.cursor.fetchone()
        if not row:
            if not silent:
                messagebox.showwarning("Aviso", "La habitación ya no existe.")
            self.selected_room_id = None
            return

        _, num, tipo, precio, estado, notas = row
        self.room_detail_title.configure(text=f"Hab. {num}")
        self.room_detail_meta.configure(text=f"{tipo}  •  S/ {float(precio):.2f}")

        self.room_type_edit.delete(0, "end")
        self.room_type_edit.insert(0, tipo or "")
        self.room_price_edit.delete(0, "end")
        self.room_price_edit.insert(0, f"{float(precio):.2f}")

        self.room_notes.delete("1.0", "end")
        self.room_notes.insert("1.0", notas or "")

        self.room_state_edit.set(ROOM_STATES.get(estado, {"label": estado}).get("label", estado))

        self.room_log.delete("1.0", "end")
        self.cursor.execute(
            """
            SELECT fecha, usuario, accion
            FROM limpieza_log
            WHERE habitacion_id = ?
            ORDER BY id DESC
            LIMIT 50
            """,
            (room_id,),
        )
        logs = self.cursor.fetchall()
        if not logs:
            self.room_log.insert("end", "✅ Sin registros de limpieza.\n")
        else:
            for fecha, usuario, accion in logs:
                self.room_log.insert("end", f"{fecha}  |  {usuario}  |  {accion}\n")

    def _room_add_dialog(self):
        if self.session.role != "admin":
            messagebox.showwarning("Acceso", "Solo el administrador puede agregar habitaciones.")
            return
        w = ctk.CTkToplevel(self.root)
        w.title("Agregar habitación")
        w.geometry("420x360")
        w.transient(self.root)
        w.grab_set()

        f = ctk.CTkFrame(w, fg_color="transparent")
        f.pack(fill="both", expand=True, padx=12, pady=12)

        n = ctk.CTkEntry(f, placeholder_text="Número (ej. 101)")
        n.pack(fill="x", pady=6)
        t = ctk.CTkEntry(f, placeholder_text="Tipo (Simple/Doble/...)")
        t.pack(fill="x", pady=6)
        p = ctk.CTkEntry(f, placeholder_text="Precio")
        p.pack(fill="x", pady=6)
        s = ctk.CTkComboBox(f, values=[ROOM_STATES[k]["label"] for k in ROOM_STATES], state="readonly")
        s.pack(fill="x", pady=6)
        s.set(ROOM_STATES["disponible"]["label"])

        notas = ctk.CTkTextbox(f, height=100)
        notas.pack(fill="both", expand=True, pady=(10, 6))

        def create():
            numero = n.get().strip()
            tipo = t.get().strip() or "Simple"
            precio = safe_float(p.get(), -1)
            if not numero or precio <= 0:
                messagebox.showerror("Error", "Número y precio válidos son obligatorios.")
                return
            estado_label = s.get()
            estado = next((k for k, v in ROOM_STATES.items() if v["label"] == estado_label), "disponible")
            try:
                self.cursor.execute(
                    "INSERT INTO habitaciones (numero, tipo, precio, estado, notas, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (numero, tipo, precio, estado, notas.get("1.0", "end").strip(), now_ts()),
                )
                self.db.commit()
                w.destroy()
                self.refresh_rooms_list()
                self.refresh_available_rooms()
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "Ya existe una habitación con ese número.")

        ctk.CTkButton(f, text="Crear", height=40, command=create).pack(pady=8)

    def _room_delete_selected(self):
        if self.session.role != "admin":
            messagebox.showwarning("Acceso", "Solo el administrador puede eliminar habitaciones.")
            return
        if not self.selected_room_id:
            messagebox.showwarning("Aviso", "Seleccione una habitación.")
            return
        self.cursor.execute("SELECT numero, estado FROM habitaciones WHERE id = ?", (self.selected_room_id,))
        row = self.cursor.fetchone()
        if not row:
            return
        numero, estado = row
        if estado == "ocupada":
            messagebox.showerror("Error", "No puede eliminar una habitación ocupada.")
            return
        if not confirm_destructive(
            self.root,
            "Eliminar habitación",
            f"¿Eliminar habitación {numero}?\n\nEsta acción borrará el registro definitivamente.",
            confirm_text="Sí, eliminar",
            cancel_text="No, conservar",
        ):
            return
        self.cursor.execute("DELETE FROM habitaciones WHERE id = ?", (self.selected_room_id,))
        self.db.commit()
        self.selected_room_id = None
        self.refresh_rooms_list()
        self.refresh_available_rooms()

    def _room_save_selected(self):
        if not self.selected_room_id:
            messagebox.showwarning("Aviso", "Seleccione una habitación.")
            return
        estado_label = self.room_state_edit.get()
        estado = next((k for k, v in ROOM_STATES.items() if v["label"] == estado_label), "disponible")
        notas = self.room_notes.get("1.0", "end").strip()

        if self.session.role == "admin":
            tipo = self.room_type_edit.get().strip() or "Simple"
            precio = safe_float(self.room_price_edit.get(), -1)
            if precio <= 0:
                messagebox.showerror("Error", "Precio inválido.")
                return
            self.cursor.execute(
                "UPDATE habitaciones SET tipo = ?, precio = ?, estado = ?, notas = ?, updated_at = ? WHERE id = ?",
                (tipo, precio, estado, notas, now_ts(), self.selected_room_id),
            )
        else:
            self.cursor.execute(
                "UPDATE habitaciones SET estado = ?, notas = ?, updated_at = ? WHERE id = ?",
                (estado, notas, now_ts(), self.selected_room_id),
            )

        self.db.commit()
        self.refresh_rooms_list()
        self.refresh_available_rooms()

    def _room_log_cleaning(self):
        if not self.selected_room_id:
            messagebox.showwarning("Aviso", "Seleccione una habitación.")
            return
        self.cursor.execute(
            "INSERT INTO limpieza_log (habitacion_id, usuario, accion, fecha) VALUES (?, ?, ?, ?)",
            (self.selected_room_id, self.session.username, "Limpieza registrada", now_ts()),
        )
        self.cursor.execute(
            "UPDATE habitaciones SET estado = ?, updated_at = ? WHERE id = ?",
            ("limpieza", now_ts(), self.selected_room_id),
        )
        self.db.commit()
        self._room_select(self.selected_room_id, silent=True)
        self.refresh_rooms_list()

    def _load_room_service_products(self):
        try:
            items = self.db.list_products_for_sale()
            self.room_service_products = {
                n: {"precio": float(p), "stock": s} for (n, p, s) in items
            }
            values = [n for (n, _p, _s) in items]
            if hasattr(self, "product_combo"):
                self.product_combo.configure(values=values)
                if values:
                    self.product_combo.set(values[0])
                else:
                    self.product_combo.set("")
            self._sync_room_service_meta()
        except Exception:
            self.room_service_products = {}
            try:
                self.product_combo.configure(values=[])
                self.product_combo.set("")
            except Exception:
                pass
            self._sync_room_service_meta()

    def _sync_room_service_meta(self):
        c = colors()
        name = (self.product_combo.get() if hasattr(self, "product_combo") else "").strip()
        info = self.room_service_products.get(name)
        if not info:
            try:
                self.product_meta.configure(text="", text_color=c["muted"])
            except Exception:
                pass
            return
        precio = float(info.get("precio", 0.0))
        stock = info.get("stock", None)
        stock_txt = "∞" if stock is None else str(stock)
        try:
            self.product_meta.configure(text=f"S/ {precio:.2f}  •  Stock: {stock_txt}", text_color=c["muted"])
        except Exception:
            pass

    def _add_consumo(self):
        if not self.selected_room_id:
            messagebox.showwarning("Aviso", "Seleccione una habitación.")
            return

        self.cursor.execute("SELECT estado FROM habitaciones WHERE id = ?", (self.selected_room_id,))
        row = self.cursor.fetchone()
        if not row or row[0] != "ocupada":
            messagebox.showwarning("Aviso", "La habitación no está ocupada. No se puede agregar consumo.")
            return

        reserva_id = self.db.get_active_reserva_id(int(self.selected_room_id))
        if not reserva_id:
            messagebox.showwarning("Error", "No se encontró una reserva activa para esta habitación.")
            return

        nombre = (self.product_combo.get() if hasattr(self, "product_combo") else "").strip()
        info = self.room_service_products.get(nombre)
        if not nombre or not info:
            messagebox.showwarning("Aviso", "Seleccione un producto.")
            return

        precio = float(info.get("precio", 0.0))
        qty = safe_int(self.product_qty.get(), 1)
        if qty <= 0:
            messagebox.showwarning("Error", "Cantidad inválida.")
            return

        total = precio * qty
        concepto = f"{nombre} x{qty}"

        try:
            self.db.add_consumo(
                reserva_id=int(reserva_id),
                concepto=concepto,
                monto=float(total),
                fecha=now_ts(),
                usuario=getattr(self.session, "username", ""),
                producto_nombre=nombre,
                producto_qty=int(qty),
            )
            messagebox.showinfo("Éxito", f"Agregado: {concepto}\nMonto: S/ {total:.2f}")
            self.product_qty.delete(0, "end")
            self.product_qty.insert(0, "1")
            self._load_room_service_products()
        except Exception as e:
            messagebox.showerror("Error", f"Error al agregar consumo: {e}")
