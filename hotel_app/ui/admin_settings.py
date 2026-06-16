import sqlite3

import customtkinter as ctk
from tkinter import filedialog, messagebox, ttk

from hotel_app.security import hash_password
from hotel_app.ui.widgets import confirm_destructive
from hotel_app.utils import now_ts


def open_settings_dialog(*, root, db, cursor, session, on_logout, create_backup):
    if session.role != "admin":
        messagebox.showwarning("Acceso", "Solo el administrador puede abrir la configuración.")
        return

    dialog = ctk.CTkToplevel(root)
    dialog.title("Configuración del Hotel")
    dialog.geometry("720x520")
    dialog.transient(root)
    dialog.grab_set()

    tabs = ctk.CTkTabview(dialog)
    tabs.pack(fill="both", expand=True, padx=12, pady=12)
    tabs.add("🏨 Hotel")
    tabs.add("👤 Usuarios")
    tabs.add("💾 Backup")

    hotel_tab = tabs.tab("🏨 Hotel")
    users_tab = tabs.tab("👤 Usuarios")
    backup_tab = tabs.tab("💾 Backup")

    def row(parent, label, value=""):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill="x", padx=12, pady=6)
        ctk.CTkLabel(f, text=label, width=160, anchor="w").pack(side="left")
        e = ctk.CTkEntry(f)
        e.pack(side="left", fill="x", expand=True, padx=(8, 0))
        if value:
            e.insert(0, value)
        return e

    e_nombre = row(hotel_tab, "Nombre:", db.get_config("hotel_nombre", "HOTEL"))
    e_direccion = row(hotel_tab, "Dirección:", db.get_config("hotel_direccion", ""))
    e_ruc = row(hotel_tab, "RUC:", db.get_config("hotel_ruc", ""))
    e_telefono = row(hotel_tab, "Teléfono:", db.get_config("hotel_telefono", ""))
    e_logo = row(hotel_tab, "Logo (ruta):", db.get_config("hotel_logo_path", ""))

    def pick_logo():
        path = filedialog.askopenfilename(
            title="Seleccionar logo",
            filetypes=[("Imágenes", "*.png;*.jpg;*.jpeg;*.gif;*.bmp"), ("Todos", "*.*")],
        )
        if path:
            e_logo.delete(0, "end")
            e_logo.insert(0, path)

    ctk.CTkButton(hotel_tab, text="🖼️ Elegir logo", command=pick_logo).pack(pady=(4, 10))

    def save_hotel():
        db.set_config("hotel_nombre", e_nombre.get().strip() or "HOTEL")
        db.set_config("hotel_direccion", e_direccion.get().strip())
        db.set_config("hotel_ruc", e_ruc.get().strip())
        db.set_config("hotel_telefono", e_telefono.get().strip())
        db.set_config("hotel_logo_path", e_logo.get().strip())
        messagebox.showinfo("Listo", "Configuración guardada.")
        dialog.destroy()
        on_logout()

    ctk.CTkButton(hotel_tab, text="💾 Guardar", height=40, command=save_hotel).pack(pady=12)

    users_frame = ctk.CTkFrame(users_tab)
    users_frame.pack(fill="both", expand=True, padx=12, pady=12)

    cols = ("Usuario", "Rol", "Activo", "Creado")
    users_tree = ttk.Treeview(users_frame, columns=cols, show="tree headings", height=12)
    for col in cols:
        users_tree.heading(col, text=col)
        users_tree.column(col, width=140)
    users_tree.pack(fill="both", expand=True)

    def load_users():
        for item in users_tree.get_children():
            users_tree.delete(item)
        cursor.execute("SELECT username, role, activo, created_at FROM usuarios ORDER BY username")
        for u, role, activo, created in cursor.fetchall():
            users_tree.insert("", "end", values=(u, role, "Sí" if activo else "No", created))

    load_users()

    def add_user():
        w = ctk.CTkToplevel(dialog)
        w.title("Nuevo usuario")
        w.geometry("420x360")
        w.transient(dialog)
        w.grab_set()

        u_e = row(w, "Usuario:")
        p1 = row(w, "Contraseña:")
        p1.configure(show="•")
        p2 = row(w, "Repetir:")
        p2.configure(show="•")
        role_e = ctk.CTkComboBox(w, values=["recepcionista", "admin"], state="readonly")
        role_e.pack(fill="x", padx=12, pady=8)
        role_e.set("recepcionista")

        def create():
            u = u_e.get().strip()
            a = p1.get().strip()
            b = p2.get().strip()
            if not u or not a:
                messagebox.showerror("Error", "Complete usuario y contraseña.")
                return
            if a != b:
                messagebox.showerror("Error", "Las contraseñas no coinciden.")
                return
            salt, pw_hash = hash_password(a)
            try:
                cursor.execute(
                    "INSERT INTO usuarios (username, salt, password_hash, role, activo, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (u, salt, pw_hash, role_e.get(), 1, now_ts()),
                )
                db.commit()
                load_users()
                w.destroy()
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "El usuario ya existe.")

        ctk.CTkButton(w, text="Crear", height=40, command=create).pack(pady=12)

    def toggle_active():
        sel = users_tree.selection()
        if not sel:
            return
        values = users_tree.item(sel[0])["values"]
        username = values[0]
        if username == "admin":
            messagebox.showwarning("Aviso", "No se puede desactivar el usuario admin.")
            return
        cursor.execute("SELECT activo FROM usuarios WHERE username = ?", (username,))
        current = cursor.fetchone()[0]
        new = 0 if current else 1
        cursor.execute("UPDATE usuarios SET activo = ? WHERE username = ?", (new, username))
        db.commit()
        load_users()

    def change_role():
        sel = users_tree.selection()
        if not sel:
            return
        values = users_tree.item(sel[0])["values"]
        username = values[0]

        cursor.execute("SELECT role FROM usuarios WHERE username = ?", (username,))
        row = cursor.fetchone()
        current_role = row[0] if row else "recepcionista"

        w = ctk.CTkToplevel(dialog)
        w.title("Cambiar rol")
        w.geometry("420x220")
        w.transient(dialog)
        w.grab_set()

        ctk.CTkLabel(w, text=f"Usuario: {username}", font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold")).pack(
            pady=(16, 8)
        )
        role_e = ctk.CTkComboBox(w, values=["recepcionista", "admin"], state="readonly")
        role_e.pack(fill="x", padx=12, pady=8)
        role_e.set(current_role if current_role in ("recepcionista", "admin") else "recepcionista")

        def save():
            cursor.execute("UPDATE usuarios SET role = ? WHERE username = ?", (role_e.get(), username))
            db.commit()
            load_users()
            w.destroy()

        ctk.CTkButton(w, text="Guardar", height=40, command=save).pack(pady=12)

    def reset_password():
        sel = users_tree.selection()
        if not sel:
            return
        values = users_tree.item(sel[0])["values"]
        username = values[0]

        w = ctk.CTkToplevel(dialog)
        w.title("Resetear contraseña")
        w.geometry("420x300")
        w.transient(dialog)
        w.grab_set()

        ctk.CTkLabel(w, text=f"Usuario: {username}", font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold")).pack(
            pady=(16, 8)
        )

        p1 = row(w, "Nueva contraseña:")
        p1.configure(show="•")
        p2 = row(w, "Repetir:")
        p2.configure(show="•")

        def save():
            a = p1.get().strip()
            b = p2.get().strip()
            if not a:
                messagebox.showerror("Error", "Ingrese la nueva contraseña.")
                return
            if a != b:
                messagebox.showerror("Error", "Las contraseñas no coinciden.")
                return
            salt, pw_hash = hash_password(a)
            cursor.execute("UPDATE usuarios SET salt = ?, password_hash = ? WHERE username = ?", (salt, pw_hash, username))
            db.commit()
            w.destroy()
            messagebox.showinfo("Listo", "Contraseña actualizada.")

        ctk.CTkButton(w, text="Guardar", height=40, command=save).pack(pady=12)

    def delete_user():
        sel = users_tree.selection()
        if not sel:
            return
        values = users_tree.item(sel[0])["values"]
        username = values[0]
        if username == "admin":
            messagebox.showwarning("Aviso", "No se puede eliminar el usuario admin.")
            return
        if not confirm_destructive(
            dialog,
            "Eliminar usuario",
            f"¿Eliminar usuario '{username}'?\n\nEsta acción borrará el usuario definitivamente.",
            confirm_text="Sí, eliminar",
            cancel_text="No, cancelar",
        ):
            return
        cursor.execute("DELETE FROM usuarios WHERE username = ?", (username,))
        db.commit()
        load_users()

    btns = ctk.CTkFrame(users_tab, fg_color="transparent")
    btns.pack(fill="x", padx=12, pady=(0, 12))
    ctk.CTkButton(btns, text="➕ Nuevo", command=add_user).pack(side="left", padx=6)
    ctk.CTkButton(btns, text="✅/⛔ Activar", command=toggle_active).pack(side="left", padx=6)
    ctk.CTkButton(btns, text="🛡️ Rol", command=change_role).pack(side="left", padx=6)
    ctk.CTkButton(btns, text="🔑 Reset clave", command=reset_password).pack(side="left", padx=6)
    ctk.CTkButton(btns, text="🗑️ Eliminar", command=delete_user).pack(side="left", padx=6)

    enabled = db.get_config("backup_enabled", "1")
    backup_switch = ctk.CTkSwitch(
        backup_tab,
        text="Backup automático",
    )
    backup_switch.pack(pady=(20, 10))
    backup_switch.select() if enabled == "1" else backup_switch.deselect()

    def save_backup():
        db.set_config("backup_enabled", "1" if backup_switch.get() else "0")
        messagebox.showinfo("Listo", "Configuración de backup guardada.")

    ctk.CTkButton(backup_tab, text="💾 Guardar", command=save_backup).pack(pady=6)
    ctk.CTkButton(backup_tab, text="📦 Crear backup ahora", command=create_backup).pack(pady=6)

    dialog.wait_window()
