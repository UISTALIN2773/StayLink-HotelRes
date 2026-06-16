import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
from datetime import datetime, timedelta

from ...utils import safe_float, safe_int
from ..theme import colors, fonts, style_textbox
from ..widgets import primary_button, run_with_busy_cursor, surface_frame


class CheckInViewMixin:
    def create_checkin_tab(self):
        tab = self.tabview.tab("📋 Check-In")
        c = colors()

        form_frame = ctk.CTkScrollableFrame(tab, fg_color=c["bg"])
        form_frame.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        ctk.CTkLabel(
            form_frame,
            text="NUEVO CHECK-IN",
            font=fonts()["h1"],
            text_color=c["text"],
        ).pack(pady=10)

        fields = [
            ("Nombre Completo:", "nombre"),
            ("DNI:", "dni"),
            ("Teléfono:", "telefono"),
        ]

        self.checkin_entries = {}
        for label, key in fields:
            frame = ctk.CTkFrame(form_frame, fg_color="transparent")
            frame.pack(fill="x", padx=20, pady=5)
            ctk.CTkLabel(frame, text=label, width=120, anchor="w").pack(side="left")
            entry = ctk.CTkEntry(frame, width=250)
            entry.pack(side="left", padx=10)
            self.checkin_entries[key] = entry
            if key in ("nombre", "dni"):
                entry.bind("<KeyRelease>", lambda _e: self.update_price_checkin())

        frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(frame, text="Habitación:", width=120, anchor="w").pack(side="left")
        self.habitacion_combo = ctk.CTkComboBox(frame, width=250, state="readonly", command=self.update_price_checkin)
        self.habitacion_combo.pack(side="left", padx=10)

        self.checkin_breakdown_label = ctk.CTkLabel(
            form_frame,
            text="",
            text_color=c["muted"],
            font=fonts()["small"],
        )
        self.checkin_breakdown_label.pack(fill="x", padx=20, pady=(0, 8))

        summary = surface_frame(form_frame, corner_radius=16)
        summary.pack(fill="x", padx=20, pady=(0, 10))
        summary.grid_columnconfigure(0, weight=1)
        summary.grid_columnconfigure(1, weight=1)
        summary.grid_columnconfigure(2, weight=1)

        ctk.CTkLabel(summary, text="TOTAL", text_color=c["muted"], font=fonts()["small"]).grid(
            row=0, column=0, sticky="w", padx=12, pady=(10, 0)
        )
        ctk.CTkLabel(summary, text="ADELANTO", text_color=c["muted"], font=fonts()["small"]).grid(
            row=0, column=1, sticky="w", padx=12, pady=(10, 0)
        )
        ctk.CTkLabel(summary, text="DEBE", text_color=c["muted"], font=fonts()["small"]).grid(
            row=0, column=2, sticky="w", padx=12, pady=(10, 0)
        )

        self.precio_label = ctk.CTkLabel(
            summary,
            text="S/ 0.00",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color=c["success"],
        )
        self.precio_label.grid(row=1, column=0, sticky="w", padx=12, pady=(0, 10))

        self.adelanto_summary_label = ctk.CTkLabel(
            summary,
            text="S/ 0.00",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=c["text"],
        )
        self.adelanto_summary_label.grid(row=1, column=1, sticky="w", padx=12, pady=(0, 10))

        self.debe_summary_label = ctk.CTkLabel(
            summary,
            text="S/ 0.00",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=c["muted"],
        )
        self.debe_summary_label.grid(row=1, column=2, sticky="w", padx=12, pady=(0, 10))

        frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(frame, text="Noches:", width=120, anchor="w").pack(side="left")
        self.noches_var = tk.StringVar(value="1")
        self.noches_entry = ctk.CTkEntry(frame, width=100, textvariable=self.noches_var)
        self.noches_entry.pack(side="left", padx=10)
        self.noches_var.trace_add("write", lambda *_: self.update_price_checkin())

        frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(frame, text="Adelanto:", width=120, anchor="w").pack(side="left")
        self.adelanto_var = tk.StringVar(value="0")
        self.adelanto_entry = ctk.CTkEntry(frame, width=100, textvariable=self.adelanto_var)
        self.adelanto_entry.pack(side="left", padx=10)
        self.adelanto_var.trace_add("write", lambda *_: self.update_price_checkin())

        self.saldo_label = ctk.CTkLabel(form_frame, text="", text_color=c["muted"], font=fonts()["small"])
        self.saldo_label.pack(fill="x", padx=20, pady=(2, 0))

        self.checkin_btn = primary_button(form_frame, "✅ REALIZAR CHECK-IN", self.realizar_checkin)
        self.checkin_btn.configure(height=58, corner_radius=16, font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"))
        self.checkin_btn.pack(pady=20, padx=20, fill="x")

        rooms_frame = ctk.CTkScrollableFrame(tab, fg_color=c["bg"], width=360)
        rooms_frame.pack(side="right", fill="y", expand=False, padx=10, pady=10)

        ctk.CTkLabel(
            rooms_frame,
            text="HABITACIONES DISPONIBLES",
            font=fonts()["h2"],
            text_color=c["text"],
        ).pack(pady=10)

        self.disponibles_text = ctk.CTkTextbox(rooms_frame, width=300)
        self.disponibles_text.pack(fill="both", expand=True, padx=10, pady=10)
        style_textbox(self.disponibles_text)

        self.refresh_available_rooms()
        self.update_price_checkin()

    def refresh_available_rooms(self):
        self.cursor.execute(
            """
            SELECT numero, tipo, precio
            FROM habitaciones
            WHERE estado = 'disponible'
            ORDER BY numero
            """
        )
        rooms = self.cursor.fetchall()

        self.disponibles_text.delete("1.0", "end")

        room_options = []
        for num, tipo, precio in rooms:
            self.disponibles_text.insert("end", f"Hab. {num}  |  {tipo}  |  S/ {float(precio):.2f}\n")
            room_options.append(f"{num} - {tipo}")

        if hasattr(self, "habitacion_combo"):
            self.habitacion_combo.configure(values=room_options)
            if room_options:
                self.habitacion_combo.set(room_options[0])
            else:
                self.habitacion_combo.set("")
        if not rooms:
            self.disponibles_text.insert("end", "✅ No hay habitaciones disponibles ahora.\n")
        try:
            self.update_price_checkin()
        except Exception:
            pass

    def update_price_checkin(self, _event=None):
        try:
            c = colors()
            selected = self.habitacion_combo.get() if hasattr(self, "habitacion_combo") else ""
            if not selected:
                if hasattr(self, "precio_label"):
                    self.precio_label.configure(text="S/ 0.00", text_color=c["muted"])
                if hasattr(self, "adelanto_summary_label"):
                    self.adelanto_summary_label.configure(text="S/ 0.00", text_color=c["muted"])
                if hasattr(self, "debe_summary_label"):
                    self.debe_summary_label.configure(text="S/ 0.00", text_color=c["muted"])
                if hasattr(self, "saldo_label"):
                    self.saldo_label.configure(text="", text_color=c["muted"])
                if hasattr(self, "checkin_breakdown_label"):
                    self.checkin_breakdown_label.configure(text="")
                if hasattr(self, "checkin_btn"):
                    self.checkin_btn.configure(state="disabled")
                return

            parts = selected.split(" - ", 1)
            num_hab = parts[0].strip()
            tipo = parts[1].strip() if len(parts) > 1 else ""

            nombre = (self.checkin_entries.get("nombre").get() if hasattr(self, "checkin_entries") else "").strip()
            dni = (self.checkin_entries.get("dni").get() if hasattr(self, "checkin_entries") else "").strip()

            noches = safe_int(self.noches_entry.get() if hasattr(self, "noches_entry") else "1", 1)
            adelanto = safe_float(self.adelanto_entry.get() if hasattr(self, "adelanto_entry") else "0", 0.0)

            self.cursor.execute("SELECT precio FROM habitaciones WHERE numero = ?", (num_hab,))
            row = self.cursor.fetchone()
            precio_noche = float(row[0]) if row else 0.0

            total = float(precio_noche) * float(max(0, noches))
            debe = total - adelanto

            invalid = noches <= 0 or adelanto < 0 or total <= 0 or adelanto > total
            if invalid:
                if hasattr(self, "checkin_breakdown_label"):
                    self.checkin_breakdown_label.configure(
                        text=f"Tipo: {tipo} | Precio/noche: S/ {precio_noche:.2f} | Noches: {noches}"
                    )
                if hasattr(self, "precio_label"):
                    self.precio_label.configure(text=f"S/ {total:.2f}", text_color=c["danger"])
                if hasattr(self, "adelanto_summary_label"):
                    self.adelanto_summary_label.configure(text=f"S/ {adelanto:.2f}", text_color=c["danger"])
                if hasattr(self, "debe_summary_label"):
                    self.debe_summary_label.configure(text="—", text_color=c["danger"])
                if hasattr(self, "saldo_label"):
                    self.saldo_label.configure(text="Revisar noches/adelanto", text_color=c["danger"])
                if hasattr(self, "checkin_btn"):
                    self.checkin_btn.configure(state="disabled")
                return

            if debe < 0:
                debe = 0.0

            if not nombre:
                if hasattr(self, "saldo_label"):
                    self.saldo_label.configure(text="Ingrese el nombre del huésped para habilitar el check-in", text_color=c["warning"])
                if hasattr(self, "checkin_btn"):
                    self.checkin_btn.configure(state="disabled")
                return

            if not dni or not dni.isdigit() or len(dni) < 8:
                if hasattr(self, "saldo_label"):
                    self.saldo_label.configure(text="Ingrese un DNI válido para habilitar el check-in", text_color=c["warning"])
                if hasattr(self, "checkin_btn"):
                    self.checkin_btn.configure(state="disabled")
                return

            if hasattr(self, "checkin_breakdown_label"):
                self.checkin_breakdown_label.configure(
                    text=f"Tipo: {tipo} | Precio/noche: S/ {precio_noche:.2f} | Noches: {noches}"
                )
            if hasattr(self, "precio_label"):
                self.precio_label.configure(text=f"S/ {total:.2f}", text_color=c["success"])
            if hasattr(self, "adelanto_summary_label"):
                self.adelanto_summary_label.configure(text=f"S/ {adelanto:.2f}", text_color=c["text"])
            if hasattr(self, "debe_summary_label"):
                self.debe_summary_label.configure(
                    text=f"S/ {debe:.2f}",
                    text_color=c["success"] if debe <= 0 else c["warning"] if debe <= total * 0.5 else c["danger"],
                )
            if hasattr(self, "saldo_label"):
                self.saldo_label.configure(
                    text=f"Adelanto: S/ {adelanto:.2f}  •  Debe: S/ {debe:.2f}",
                    text_color=c["success"] if debe <= 0 else c["muted"],
                )
            if hasattr(self, "checkin_btn"):
                self.checkin_btn.configure(state="normal")
        except Exception:
            try:
                if hasattr(self, "checkin_btn"):
                    self.checkin_btn.configure(state="disabled")
            except Exception:
                pass

    def realizar_checkin(self):
        def _do():
            nombre = self.checkin_entries["nombre"].get().strip()
            dni = self.checkin_entries["dni"].get().strip()
            telefono = self.checkin_entries["telefono"].get().strip()
            selected = self.habitacion_combo.get()
            noches = safe_int(self.noches_entry.get(), 1)
            adelanto = safe_float(self.adelanto_entry.get(), 0.0)

            if not all([nombre, dni, selected]):
                messagebox.showerror("Error", "Complete todos los campos obligatorios")
                return
            if not dni.isdigit() or len(dni) < 8:
                messagebox.showerror("Error", "DNI inválido.")
                return
            if noches <= 0:
                messagebox.showerror("Error", "Las noches deben ser mayores a 0")
                return

            self.cursor.execute("SELECT blacklist FROM huespedes WHERE dni = ?", (dni,))
            row = self.cursor.fetchone()
            if row and int(row[0]) == 1:
                messagebox.showerror("Bloqueado", "Este huésped está en lista negra.")
                return

            num_hab = selected.split(" - ")[0].strip()
            self.cursor.execute("SELECT id, precio FROM habitaciones WHERE numero = ?", (num_hab,))
            fetched = self.cursor.fetchone()
            if not fetched:
                messagebox.showerror("Error", "La habitación seleccionada no existe.")
                return
            hab_id, precio = fetched

            precio_total = float(precio) * float(noches)
            if adelanto < 0 or adelanto > precio_total:
                messagebox.showerror("Error", "Adelanto inválido.")
                return
            if adelanto > 0:
                self.cursor.execute("SELECT id FROM caja_sesiones WHERE closed_at IS NULL ORDER BY opened_at DESC LIMIT 1")
                if not self.cursor.fetchone():
                    messagebox.showerror("Caja cerrada", "Abra caja para registrar adelantos.")
                    return

            fecha_entrada = datetime.now().strftime("%Y-%m-%d %H:%M")
            fecha_salida = (datetime.now() + timedelta(days=noches)).strftime("%Y-%m-%d")

            self.cursor.execute(
                """
                INSERT INTO huespedes (dni, nombre, telefono)
                VALUES (?, ?, ?)
                ON CONFLICT(dni) DO UPDATE SET
                  nombre=excluded.nombre,
                  telefono=excluded.telefono
                """,
                (dni, nombre, telefono),
            )

            self.cursor.execute(
                """
                INSERT INTO reservas
                (habitacion_id, nombre_huesped, dni, telefono, fecha_entrada,
                 fecha_salida, noches, precio_total, adelanto, fecha_checkin)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (hab_id, nombre, dni, telefono, fecha_entrada, fecha_salida, noches, precio_total, adelanto, fecha_entrada),
            )

            self.cursor.execute("UPDATE habitaciones SET estado = ? WHERE id = ?", ("ocupada", hab_id))
            self.db.commit()

            try:
                self.update_price_checkin()
            except Exception:
                pass

            messagebox.showinfo("Éxito", f"Check-in realizado\nHabitación: {num_hab}\nHuésped: {nombre}")

            for entry in self.checkin_entries.values():
                entry.delete(0, "end")
            self.noches_entry.delete(0, "end")
            self.noches_entry.insert(0, "1")
            self.adelanto_entry.delete(0, "end")
            self.adelanto_entry.insert(0, "0")

            self.refresh_available_rooms()
            self.refresh_checkout_list()
            self.refresh_guests_list()
            self.refresh_dashboard()
            try:
                self.refresh_rooms_list()
            except Exception:
                pass

        try:
            run_with_busy_cursor(self.root, _do)
        except Exception as e:
            messagebox.showerror("Error", f"Error al realizar check-in: {str(e)}")
