import customtkinter as ctk
from tkinter import filedialog, messagebox, ttk
from datetime import datetime
import os
import webbrowser
from urllib.parse import quote as urlquote

from ...constants import PAYMENT_TYPES
from ...utils import now_ts, safe_float, safe_int
from ..theme import colors, fonts, style_textbox
from ..widgets import confirm_destructive, icon_button, primary_button, run_with_busy_cursor, secondary_button, stat_card, surface_frame


class CheckoutViewMixin:
    def _load_products(self):
        try:
            items = self.db.list_products_for_sale()
            self.checkout_products = {n: {"precio": float(p), "stock": s} for (n, p, s) in items}
            values = [n for (n, _p, _s) in items]
            if hasattr(self, "product_combo"):
                self.product_combo.configure(values=values)
                if values:
                    self.product_combo.set(values[0])
        except Exception:
            pass

    def _add_product_consumption(self):
        selection = self.checkout_tree.selection()
        if not selection:
            messagebox.showwarning("Aviso", "Seleccione un huésped primero")
            return
        nombre = (self.product_combo.get() if hasattr(self, "product_combo") else "").strip()
        if not nombre:
            messagebox.showwarning("Aviso", "Seleccione un producto")
            return
        qty = safe_int(self.product_qty.get() if hasattr(self, "product_qty") else "1", 1)
        if qty <= 0:
            qty = 1

        info = getattr(self, "checkout_products", {}).get(nombre)
        if not info:
            messagebox.showerror("Error", "Producto no disponible.")
            return
        precio = float(info.get("precio", 0.0))

        item = self.checkout_tree.item(selection[0])
        rid = int(item["values"][0])

        concepto = f"{nombre} x{qty}"
        monto = float(precio) * float(qty)
        try:
            usuario = getattr(getattr(self, "session", None), "username", "")
            self.db.add_consumo(
                reserva_id=rid,
                concepto=concepto,
                monto=monto,
                fecha=now_ts(),
                usuario=usuario,
                producto_nombre=nombre,
                producto_qty=int(qty),
            )
            self.show_checkout_detail(None)
            self.refresh_checkout_list()
            self._load_products()
            messagebox.showinfo("Éxito", "Consumo agregado correctamente")
        except Exception as e:
            messagebox.showerror("Error", f"Error al agregar consumo: {str(e)}")

    def create_checkout_tab(self):
        tab = self.tabview.tab("🚪 Check-Out")
        c = colors()

        header = ctk.CTkFrame(tab, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(10, 6))
        ctk.CTkLabel(header, text="Check-out", font=fonts()["h1"], text_color=c["text"]).pack(side="left")
        icon_button(header, "🔄", self.refresh_checkout_list).pack(side="right")

        list_frame = surface_frame(tab, corner_radius=16)
        list_frame.configure(width=420)
        list_frame.pack(side="left", fill="y", expand=False, padx=10, pady=(0, 10))

        list_header = ctk.CTkFrame(list_frame, fg_color="transparent")
        list_header.pack(fill="x", padx=12, pady=(12, 8))
        ctk.CTkLabel(list_header, text="Huéspedes activos", font=fonts()["h2"], text_color=c["text"]).pack(side="left")

        search_frame = ctk.CTkFrame(list_frame, fg_color="transparent")
        search_frame.pack(fill="x", padx=12, pady=(0, 8))
        self.checkout_search = ctk.CTkEntry(search_frame, placeholder_text="Buscar (nombre/DNI/teléfono/hab)")
        self.checkout_search.pack(fill="x")
        self.checkout_search.bind("<KeyRelease>", lambda _e: self.refresh_checkout_list())

        tree_frame = ctk.CTkFrame(list_frame, fg_color="transparent")
        tree_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        columns = ("ID", "Habitación", "Huésped", "Entrada", "Salida", "Debe")
        self.checkout_tree = ttk.Treeview(tree_frame, columns=columns, show="tree headings", height=15)
        for col in columns:
            self.checkout_tree.heading(col, text=col)
            self.checkout_tree.column(col, width=100)

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.checkout_tree.yview)
        self.checkout_tree.configure(yscrollcommand=scrollbar.set)

        self.checkout_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.checkout_empty = ctk.CTkFrame(tree_frame, fg_color="transparent")
        ctk.CTkLabel(self.checkout_empty, text="🚪", font=ctk.CTkFont(size=40, weight="bold"), text_color=c["muted"]).pack(
            pady=(0, 8)
        )
        ctk.CTkLabel(
            self.checkout_empty,
            text="No hay check-outs pendientes",
            font=fonts()["h2"],
            text_color=c["text"],
        ).pack()
        ctk.CTkLabel(
            self.checkout_empty,
            text="Cuando haya huéspedes activos, aparecerán aquí.",
            font=fonts()["small"],
            text_color=c["muted"],
        ).pack(pady=(6, 0))
        self.checkout_empty.place_forget()

        detail_frame = ctk.CTkScrollableFrame(tab, width=520, fg_color=c["bg"])
        detail_frame.pack(side="right", fill="both", expand=True, padx=10, pady=(0, 10))

        ctk.CTkLabel(detail_frame, text="Detalle", font=fonts()["h2"], text_color=c["text"]).pack(pady=(10, 8))

        info = surface_frame(detail_frame, corner_radius=16)
        info.pack(fill="x", padx=10, pady=(0, 10))
        info_inner = ctk.CTkFrame(info, fg_color="transparent")
        info_inner.pack(fill="x", padx=12, pady=12)
        info_inner.grid_columnconfigure(0, weight=1)
        info_inner.grid_columnconfigure(1, weight=1)

        self.checkout_room_label = ctk.CTkLabel(info_inner, text="Habitación: —", text_color=c["text"], font=fonts()["body"])
        self.checkout_room_label.grid(row=0, column=0, sticky="w", pady=2)
        self.checkout_guest_label = ctk.CTkLabel(info_inner, text="Huésped: —", text_color=c["text"], font=fonts()["body"])
        self.checkout_guest_label.grid(row=1, column=0, sticky="w", pady=2)
        self.checkout_dates_label = ctk.CTkLabel(info_inner, text="Entrada/Salida: —", text_color=c["muted"], font=fonts()["small"])
        self.checkout_dates_label.grid(row=2, column=0, sticky="w", pady=(2, 0))

        self.checkout_doc_label = ctk.CTkLabel(info_inner, text="DNI: —", text_color=c["text"], font=fonts()["body"])
        self.checkout_doc_label.grid(row=0, column=1, sticky="w", pady=2, padx=(12, 0))
        self.checkout_phone_label = ctk.CTkLabel(info_inner, text="Tel: —", text_color=c["text"], font=fonts()["body"])
        self.checkout_phone_label.grid(row=1, column=1, sticky="w", pady=2, padx=(12, 0))
        self.checkout_nights_label = ctk.CTkLabel(info_inner, text="Noches: —", text_color=c["muted"], font=fonts()["small"])
        self.checkout_nights_label.grid(row=2, column=1, sticky="w", pady=(2, 0), padx=(12, 0))

        stats = ctk.CTkFrame(detail_frame, fg_color="transparent")
        stats.pack(fill="x", padx=10, pady=(0, 10))
        stats.grid_columnconfigure(0, weight=1)
        stats.grid_columnconfigure(1, weight=1)
        stats.grid_columnconfigure(2, weight=1)

        card_total, self.checkout_total_value = stat_card(stats, "Total a pagar", "💵")
        card_hosp, self.checkout_hosp_value = stat_card(stats, "Hospedaje", "🛏️")
        card_extra, self.checkout_extra_value = stat_card(stats, "Extras", "🧾")
        card_total.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        card_hosp.grid(row=0, column=1, sticky="nsew", padx=(0, 10))
        card_extra.grid(row=0, column=2, sticky="nsew")

        consumos_box = surface_frame(detail_frame, corner_radius=16)
        consumos_box.pack(fill="x", padx=10, pady=(0, 10))
        consumos_header = ctk.CTkFrame(consumos_box, fg_color="transparent")
        consumos_header.pack(fill="x", padx=12, pady=(12, 8))
        ctk.CTkLabel(consumos_header, text="Consumos", font=fonts()["h2"], text_color=c["text"]).pack(side="left")

        consumos_table = ctk.CTkFrame(consumos_box, fg_color="transparent")
        consumos_table.pack(fill="x", padx=12, pady=(0, 12))
        ccols = ("Fecha", "Concepto", "Monto")
        self.checkout_consumos_tree = ttk.Treeview(consumos_table, columns=ccols, show="headings", height=7)
        for col in ccols:
            self.checkout_consumos_tree.heading(col, text=col)
        self.checkout_consumos_tree.column("Fecha", width=120, anchor="w")
        self.checkout_consumos_tree.column("Concepto", width=220, anchor="w")
        self.checkout_consumos_tree.column("Monto", width=100, anchor="e")
        self.checkout_consumos_tree.pack(fill="x")

        ctk.CTkLabel(detail_frame, text="Agregar consumo", font=fonts()["small"], text_color=c["muted"]).pack(
            anchor="w", padx=12, pady=(6, 4)
        )

        quick = ctk.CTkFrame(detail_frame, fg_color="transparent")
        quick.pack(fill="x", padx=10, pady=(0, 6))
        self.product_combo = ctk.CTkComboBox(quick, values=[], state="readonly", width=220)
        self.product_combo.pack(side="left", padx=5)
        self.product_qty = ctk.CTkEntry(quick, width=70, placeholder_text="Cant.")
        self.product_qty.pack(side="left", padx=5)
        self.product_qty.insert(0, "1")
        secondary_button(quick, "Agregar", self._add_product_consumption).pack(side="left", padx=5)

        frame = ctk.CTkFrame(detail_frame, fg_color="transparent")
        frame.pack(fill="x", padx=10)
        self.consumo_concepto = ctk.CTkEntry(frame, placeholder_text="Concepto", width=200)
        self.consumo_concepto.pack(side="left", padx=5)
        self.consumo_monto = ctk.CTkEntry(frame, placeholder_text="Monto", width=80)
        self.consumo_monto.pack(side="left", padx=5)

        secondary_button(detail_frame, "Guardar consumo", self.agregar_consumo).pack(pady=6)

        ctk.CTkLabel(detail_frame, text="Pago", font=fonts()["small"], text_color=c["muted"]).pack(pady=(14, 5))
        pay = ctk.CTkFrame(detail_frame, fg_color="transparent")
        pay.pack(fill="x", padx=10)
        self.payment_type = ctk.CTkComboBox(pay, values=PAYMENT_TYPES, width=160, state="readonly")
        self.payment_type.pack(side="left", padx=5)
        self.payment_type.set(PAYMENT_TYPES[0])
        self.payment_amount = ctk.CTkEntry(pay, placeholder_text="Monto", width=120)
        self.payment_amount.pack(side="left", padx=5)
        self.payment_amount.insert(0, "")

        tools = ctk.CTkFrame(detail_frame, fg_color="transparent")
        tools.pack(fill="x", padx=10, pady=(10, 0))
        secondary_button(tools, "Vista previa", self.preview_ticket).pack(side="left", padx=5)
        secondary_button(tools, "Imprimir", self.imprimir_ticket).pack(side="left", padx=5)

        btn_checkout = primary_button(detail_frame, "Realizar check-out", self.realizar_checkout)
        btn_checkout.configure(height=58, corner_radius=16)
        btn_checkout.pack(pady=18, padx=10, fill="x")

        self.checkout_tree.bind("<<TreeviewSelect>>", self.show_checkout_detail)
        self.refresh_checkout_list()
        self._load_products()

    def refresh_checkout_list(self):
        for item in self.checkout_tree.get_children():
            self.checkout_tree.delete(item)

        search = (self.checkout_search.get() if hasattr(self, "checkout_search") else "").strip().lower()
        where = ""
        params: list[str] = []
        if search:
            s = f"%{search}%"
            where = " AND (LOWER(r.nombre_huesped) LIKE ? OR r.dni LIKE ? OR r.telefono LIKE ? OR h.numero LIKE ?)"
            params = [s, s, s, s]

        self.cursor.execute(
            f"""
            SELECT r.id, h.numero, r.nombre_huesped, r.fecha_entrada,
                   r.fecha_salida, r.precio_total, r.adelanto
            FROM reservas r
            JOIN habitaciones h ON r.habitacion_id = h.id
            WHERE r.estado = 'activa' {where}
            ORDER BY h.numero
            """,
            tuple(params),
        )

        for rid, num, nombre, entrada, salida, total, adelanto in self.cursor.fetchall():
            self.cursor.execute("SELECT COALESCE(SUM(monto), 0) FROM consumos WHERE reserva_id = ?", (rid,))
            extras = float(self.cursor.fetchone()[0] or 0)

            debe = float(total) + extras - float(adelanto or 0)
            if debe < 0:
                debe = 0.0

            self.checkout_tree.insert("", "end", values=(rid, num, nombre, entrada.split()[0], salida, f"S/ {debe:.2f}"))

        try:
            if len(self.checkout_tree.get_children()) == 0:
                self.checkout_empty.place(relx=0.5, rely=0.5, anchor="center")
            else:
                self.checkout_empty.place_forget()
        except Exception:
            pass

    def show_checkout_detail(self, _event):
        selection = self.checkout_tree.selection()
        if not selection:
            return

        item = self.checkout_tree.item(selection[0])
        rid = item["values"][0]

        self.cursor.execute(
            """
            SELECT r.*, h.numero, h.precio
            FROM reservas r
            JOIN habitaciones h ON r.habitacion_id = h.id
            WHERE r.id = ?
            """,
            (rid,),
        )
        data = self.cursor.fetchone()
        if not data:
            return

        self.cursor.execute("SELECT concepto, monto, fecha FROM consumos WHERE reserva_id = ?", (rid,))
        consumos = self.cursor.fetchall()

        total_consumos = sum(float(c[1]) for c in consumos) if consumos else 0.0
        total_final = float(data[8]) + total_consumos - float(data[9] or 0)
        if total_final < 0:
            total_final = 0.0

        try:
            self.checkout_room_label.configure(text=f"Habitación: {data[11]}")
            self.checkout_guest_label.configure(text=f"Huésped: {data[2]}")
            self.checkout_doc_label.configure(text=f"DNI: {data[3]}")
            self.checkout_phone_label.configure(text=f"Tel: {data[4]}")
            self.checkout_dates_label.configure(text=f"Entrada: {data[5]}  •  Salida: {data[6]}")
            self.checkout_nights_label.configure(text=f"Noches: {data[7]}")
        except Exception:
            pass

        try:
            self.checkout_total_value.configure(text=f"S/ {float(total_final):.2f}")
            self.checkout_hosp_value.configure(text=f"S/ {float(data[8]):.2f}")
            self.checkout_extra_value.configure(text=f"S/ {float(total_consumos):.2f}")
        except Exception:
            pass

        if hasattr(self, "checkout_consumos_tree"):
            try:
                for item in self.checkout_consumos_tree.get_children():
                    self.checkout_consumos_tree.delete(item)
            except Exception:
                pass
            if consumos:
                for concepto, monto, fecha in consumos:
                    f = str(fecha)
                    fecha_only = f.split()[0] if f else ""
                    self.checkout_consumos_tree.insert(
                        "", "end", values=(fecha_only, str(concepto), f"S/ {float(monto):.2f}")
                    )
            else:
                self.checkout_consumos_tree.insert("", "end", values=("", "Sin consumos registrados", ""))

        if hasattr(self, "payment_amount"):
            self.payment_amount.delete(0, "end")
            self.payment_amount.insert(0, f"{float(total_final):.2f}")

    def realizar_checkout(self):
        def _do():
            selection = self.checkout_tree.selection()
            if not selection:
                messagebox.showwarning("Aviso", "Seleccione un huésped primero")
                return

            item = self.checkout_tree.item(selection[0])
            rid = item["values"][0]
            nombre = item["values"][2]

            if not confirm_destructive(
                self.root,
                "Confirmar check-out",
                f"¿Estás seguro de realizar el check-out de {nombre}?\n\nEsta acción cerrará la cuenta y pasará la habitación a Limpieza.",
                confirm_text="Sí, cerrar cuenta",
                cancel_text="No, cancelar",
            ):
                return

            fecha_checkout = datetime.now().strftime("%Y-%m-%d %H:%M")

            self.cursor.execute("SELECT precio_total, adelanto FROM reservas WHERE id = ?", (rid,))
            base = self.cursor.fetchone()
            if not base:
                messagebox.showerror("Error", "Reserva no encontrada.")
                return
            precio_total, adelanto = base

            self.cursor.execute("SELECT COALESCE(SUM(monto), 0) FROM consumos WHERE reserva_id = ?", (rid,))
            extras = float(self.cursor.fetchone()[0] or 0)

            total_final = float(precio_total) + extras - float(adelanto or 0)
            if total_final < 0:
                total_final = 0.0

            monto_pagado = safe_float(self.payment_amount.get() if hasattr(self, "payment_amount") else "", total_final)
            if monto_pagado < 0:
                messagebox.showerror("Error", "Monto de pago inválido.")
                return
            if monto_pagado > total_final:
                monto_pagado = total_final

            tipo_pago = self.payment_type.get() if hasattr(self, "payment_type") else "Efectivo"
            if monto_pagado > 0:
                self.cursor.execute("SELECT id FROM caja_sesiones WHERE closed_at IS NULL ORDER BY opened_at DESC LIMIT 1")
                if not self.cursor.fetchone():
                    messagebox.showerror("Caja cerrada", "Abra caja para registrar pagos.")
                    return
                self.cursor.execute(
                    "INSERT INTO pagos (reserva_id, tipo_pago, monto, fecha) VALUES (?, ?, ?, ?)",
                    (rid, tipo_pago, monto_pagado, now_ts()),
                )

            self.cursor.execute(
                "UPDATE reservas SET estado = 'finalizada', fecha_checkout = ? WHERE id = ?",
                (fecha_checkout, rid),
            )
            self.cursor.execute(
                """
                UPDATE habitaciones
                SET estado = 'limpieza', updated_at = ?
                WHERE id = (SELECT habitacion_id FROM reservas WHERE id = ?)
                """,
                (now_ts(), rid),
            )

            self.db.commit()
            messagebox.showinfo("Éxito", "Check-out realizado exitosamente")

            self.refresh_checkout_list()
            self.refresh_available_rooms()
            self.refresh_rooms_list()
            self.refresh_guests_list()
            self.refresh_cashier()
            self.refresh_dashboard()
            try:
                self.checkout_room_label.configure(text="Habitación: —")
                self.checkout_guest_label.configure(text="Huésped: —")
                self.checkout_doc_label.configure(text="DNI: —")
                self.checkout_phone_label.configure(text="Tel: —")
                self.checkout_dates_label.configure(text="Entrada/Salida: —")
                self.checkout_nights_label.configure(text="Noches: —")
            except Exception:
                pass
            try:
                self.checkout_total_value.configure(text="—")
                self.checkout_hosp_value.configure(text="—")
                self.checkout_extra_value.configure(text="—")
            except Exception:
                pass
            try:
                for item in self.checkout_consumos_tree.get_children():
                    self.checkout_consumos_tree.delete(item)
            except Exception:
                pass
        try:
            run_with_busy_cursor(self.root, _do)
        except Exception as e:
            messagebox.showerror("Error", f"Error al realizar check-out: {str(e)}")

    def agregar_consumo(self):
        selection = self.checkout_tree.selection()
        if not selection:
            messagebox.showwarning("Aviso", "Seleccione un huésped primero")
            return

        try:
            concepto = self.consumo_concepto.get().strip()
            monto = float(self.consumo_monto.get())

            if not concepto or monto <= 0:
                messagebox.showerror("Error", "Complete todos los campos correctamente")
                return

            item = self.checkout_tree.item(selection[0])
            rid = int(item["values"][0])
            usuario = getattr(getattr(self, "session", None), "username", "")
            self.db.add_consumo(
                reserva_id=rid,
                concepto=concepto,
                monto=float(monto),
                fecha=now_ts(),
                usuario=usuario,
            )

            self.consumo_concepto.delete(0, "end")
            self.consumo_monto.delete(0, "end")

            self.show_checkout_detail(None)
            self.refresh_checkout_list()

            messagebox.showinfo("Éxito", "Consumo agregado correctamente")
        except Exception as e:
            messagebox.showerror("Error", f"Error al agregar consumo: {str(e)}")

    def _generate_ticket_text(self, rid: int) -> str:
        self.cursor.execute(
            """
            SELECT r.*, h.numero
            FROM reservas r
            JOIN habitaciones h ON r.habitacion_id = h.id
            WHERE r.id = ?
            """,
            (rid,),
        )
        data = self.cursor.fetchone()
        if not data:
            raise ValueError("Reserva no encontrada")

        self.cursor.execute("SELECT concepto, monto FROM consumos WHERE reserva_id = ? ORDER BY id", (rid,))
        consumos = self.cursor.fetchall()

        self.cursor.execute("SELECT tipo_pago, monto, fecha FROM pagos WHERE reserva_id = ? ORDER BY id", (rid,))
        pagos = self.cursor.fetchall()

        total_consumos = sum(float(c[1]) for c in consumos) if consumos else 0.0
        total_pagos = sum(float(p[1]) for p in pagos) if pagos else 0.0
        total_final = float(data[8]) + total_consumos - float(data[9] or 0)
        if total_final < 0:
            total_final = 0.0

        hotel_nombre = self.db.get_config("hotel_nombre", "HOTEL")
        hotel_direccion = self.db.get_config("hotel_direccion", "")
        hotel_ruc = self.db.get_config("hotel_ruc", "")
        hotel_telefono = self.db.get_config("hotel_telefono", "")

        header = hotel_nombre
        sub: list[str] = []
        if hotel_direccion:
            sub.append(hotel_direccion)
        if hotel_ruc:
            sub.append(f"RUC: {hotel_ruc}")
        if hotel_telefono:
            sub.append(f"Tel: {hotel_telefono}")
        subline = " | ".join(sub) if sub else ""

        ticket = f"""{'='*50}
{header.center(50)}
{'='*50}
{subline.center(50) if subline else ''}

Fecha: {now_ts()}
Ticket N°: {rid:06d}

{'─'*50}
DATOS DEL HUÉSPED
{'─'*50}
Nombre:      {data[2]}
DNI:         {data[3]}
Teléfono:    {data[4]}

{'─'*50}
DETALLE DE HOSPEDAJE
{'─'*50}
Habitación:  {data[13]}
Entrada:     {data[5]}
Salida:      {data[6]}
Noches:      {data[7]}

{'─'*50}
CARGOS
{'─'*50}
Hospedaje              S/ {float(data[8]):.2f}
"""

        if consumos:
            ticket += "\nConsumos Extras:\n"
            for concepto, monto in consumos:
                ticket += f"{str(concepto)[:20]:20s}   S/ {float(monto):>7.2f}\n"

        ticket += f"""
{'─'*50}
Subtotal:              S/ {float(data[8]) + total_consumos:>7.2f}
Adelanto:             -S/ {float(data[9] or 0):>7.2f}
{'─'*50}
TOTAL:                 S/ {total_final:>7.2f}
"""

        if pagos:
            ticket += f"\nPagos registrados:      S/ {total_pagos:>7.2f}\n"
            for tipo, monto, fecha in pagos:
                ticket += f"  • {tipo:12s}  S/ {float(monto):>7.2f}  ({fecha})\n"

        ticket += f"""
{'='*50}
Gracias por su preferencia
{'='*50}
"""
        return ticket

    def preview_ticket(self):
        selection = self.checkout_tree.selection()
        if not selection:
            messagebox.showwarning("Aviso", "Seleccione un huésped primero")
            return

        item = self.checkout_tree.item(selection[0])
        rid = int(item["values"][0])

        try:
            ticket = self._generate_ticket_text(rid)
        except Exception as e:
            messagebox.showerror("Error", str(e))
            return

        w = ctk.CTkToplevel(self.root)
        w.title("Vista previa - Ticket")
        w.geometry("720x640")
        w.transient(self.root)
        w.grab_set()

        box = ctk.CTkTextbox(w)
        box.pack(fill="both", expand=True, padx=12, pady=12)
        box.insert("1.0", ticket)

        btns = ctk.CTkFrame(w, fg_color="transparent")
        btns.pack(fill="x", padx=12, pady=(0, 12))

        def copy():
            self.root.clipboard_clear()
            self.root.clipboard_append(ticket)
            messagebox.showinfo("Listo", "Ticket copiado al portapapeles.")

        def whatsapp():
            text = f"{self.db.get_config('hotel_nombre','HOTEL')} - Ticket #{rid}\n\n{ticket}"
            url = "https://wa.me/?text=" + urlquote(text)
            try:
                webbrowser.open(url)
            except Exception:
                messagebox.showwarning("Aviso", "No se pudo abrir WhatsApp Web.")

        def save():
            initial = f"ticket_{rid}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            path = filedialog.asksaveasfilename(
                title="Guardar ticket",
                defaultextension=".txt",
                initialfile=initial,
                filetypes=[("Texto", "*.txt"), ("Todos", "*.*")],
            )
            if not path:
                return
            with open(path, "w", encoding="utf-8") as f:
                f.write(ticket)
            try:
                if os.name == "nt":
                    os.startfile(path)
            except Exception:
                pass

        ctk.CTkButton(btns, text="📋 Copiar", command=copy).pack(side="left", padx=6)
        ctk.CTkButton(btns, text="🖨️ Imprimir", command=self.imprimir_ticket).pack(side="left", padx=6)
        ctk.CTkButton(btns, text="WhatsApp", command=whatsapp).pack(side="left", padx=6)
        ctk.CTkButton(btns, text="💾 Guardar", command=save).pack(side="left", padx=6)
        ctk.CTkButton(btns, text="Cerrar", command=w.destroy).pack(side="right", padx=6)

    def imprimir_ticket(self):
        selection = self.checkout_tree.selection()
        if not selection:
            messagebox.showwarning("Aviso", "Seleccione un huésped primero")
            return

        item = self.checkout_tree.item(selection[0])
        rid = item["values"][0]

        try:
            ticket = self._generate_ticket_text(int(rid))
        except Exception as e:
            messagebox.showerror("Error", str(e))
            return

        filename = f"ticket_{rid}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(ticket)

        messagebox.showinfo("Éxito", f"Ticket guardado: {filename}\n\nSe abrirá automáticamente.")

        try:
            if os.name == "nt":
                try:
                    os.startfile(filename, "print")
                except Exception:
                    os.startfile(filename)
            elif os.name == "posix":
                if hasattr(os, "uname") and os.uname().sysname == "Linux":
                    os.system(f"xdg-open {filename}")
                else:
                    os.system(f"open {filename}")
        except Exception:
            pass
