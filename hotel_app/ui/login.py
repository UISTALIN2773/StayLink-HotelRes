import customtkinter as ctk

from ..security import verify_password
from ..session import UserSession
from .theme import apply_window_style, colors, font, fonts
from .widgets import primary_button


def login_flow(root: ctk.CTk, cursor, hotel_nombre: str) -> UserSession | None:
    c = colors()
    dialog = ctk.CTkToplevel(root)
    dialog.title(f"Acceso - {hotel_nombre}")
    dialog.geometry("440x340")
    dialog.resizable(False, False)
    dialog.transient(root)
    dialog.grab_set()
    apply_window_style(dialog)

    container = ctk.CTkFrame(dialog, fg_color=c["surface"], corner_radius=16, border_width=1, border_color=c["border"])
    container.pack(fill="both", expand=True, padx=16, pady=16)

    ctk.CTkLabel(
        container,
        text=hotel_nombre,
        font=fonts()["title"],
        text_color=c["text"],
    ).pack(pady=(8, 6))
    ctk.CTkLabel(container, text="Iniciar sesión", text_color=c["muted"], font=font(13)).pack(pady=(0, 12))

    user_entry = ctk.CTkEntry(container, placeholder_text="Usuario", height=40)
    user_entry.pack(fill="x", padx=10, pady=8)
    pass_entry = ctk.CTkEntry(container, placeholder_text="Contraseña", show="•", height=40)
    pass_entry.pack(fill="x", padx=10, pady=8)

    msg_label = ctk.CTkLabel(container, text="", text_color=c["danger"], font=font(12))
    msg_label.pack(pady=(8, 0))

    session: dict[str, UserSession] = {}

    def submit():
        username = user_entry.get().strip()
        password = pass_entry.get().strip()
        if not username or not password:
            msg_label.configure(text="Ingrese usuario y contraseña.")
            return

        cursor.execute(
            "SELECT username, salt, password_hash, role, activo FROM usuarios WHERE username = ?",
            (username,),
        )
        row = cursor.fetchone()
        if not row:
            msg_label.configure(text="Usuario o contraseña inválidos.")
            return
        u, salt, pw_hash, role, activo = row
        if not activo:
            msg_label.configure(text="Usuario desactivado.")
            return
        if not verify_password(password, salt, pw_hash):
            msg_label.configure(text="Usuario o contraseña inválidos.")
            return

        session["value"] = UserSession(username=u, role=role)
        dialog.destroy()

    primary_button(container, "🔐 Entrar", submit).pack(fill="x", padx=10, pady=(16, 8))
    ctk.CTkLabel(
        container,
        text="Usuario inicial: admin   Contraseña: admin123",
        text_color=c["muted"],
        font=font(12),
    ).pack(pady=(6, 0))

    user_entry.focus_set()
    dialog.bind("<Return>", lambda _e: submit())
    dialog.wait_window()

    return session.get("value")
