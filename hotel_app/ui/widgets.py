import customtkinter as ctk
import tkinter as tk

from .theme import RADIUS_MD, RADIUS_SM, colors, font, fonts


def card_frame(parent, *, variant: str = "surface", corner_radius: int = RADIUS_MD):
    c = colors()
    fg = c["surface"] if variant == "surface" else c["surface2"]
    return ctk.CTkFrame(
        parent,
        fg_color=fg,
        corner_radius=corner_radius,
        border_width=1,
        border_color=c["border"],
    )


def primary_button(parent, text: str, command, fg: str | None = None, hover: str | None = None):
    c = colors()
    return ctk.CTkButton(
        parent,
        text=text,
        command=command,
        height=46,
        corner_radius=RADIUS_SM,
        font=font(14, "bold"),
        fg_color=fg or c["accent"],
        hover_color=hover or c["accent_hover"],
        text_color=c["on_accent"],
    )


def secondary_button(parent, text: str, command):
    c = colors()
    return ctk.CTkButton(
        parent,
        text=text,
        command=command,
        height=44,
        corner_radius=RADIUS_SM,
        font=font(13, "bold"),
        fg_color=c["surface2"],
        hover_color=c["surface2_hover"],
        text_color=c["text"],
        border_width=1,
        border_color=c["border"],
    )


def danger_button(parent, text: str, command):
    c = colors()
    return ctk.CTkButton(
        parent,
        text=text,
        command=command,
        height=44,
        corner_radius=RADIUS_SM,
        font=font(13, "bold"),
        fg_color=c["danger"],
        hover_color=c["danger_hover"],
        text_color="#FFFFFF",
    )


def icon_button(parent, text: str, command, *, width: int = 44):
    c = colors()
    return ctk.CTkButton(
        parent,
        text=text,
        command=command,
        width=width,
        height=40,
        corner_radius=RADIUS_SM,
        font=font(14, "bold"),
        fg_color=c["surface2"],
        hover_color=c["surface2_hover"],
        text_color=c["text"],
        border_width=1,
        border_color=c["border"],
    )


def surface_frame(parent, *, corner_radius: int = RADIUS_MD):
    return card_frame(parent, variant="surface", corner_radius=corner_radius)


def surface2_frame(parent, *, corner_radius: int = RADIUS_MD):
    return card_frame(parent, variant="surface2", corner_radius=corner_radius)


def section_title(parent, text: str):
    c = colors()
    return ctk.CTkLabel(parent, text=text, font=fonts()["h1"], text_color=c["text"])


def muted_label(parent, text: str):
    c = colors()
    return ctk.CTkLabel(parent, text=text, font=fonts()["small"], text_color=c["muted"])


def stat_card(parent, title: str, icon: str):
    c = colors()
    f = card_frame(parent, variant="surface", corner_radius=RADIUS_MD)
    header = ctk.CTkFrame(f, fg_color="transparent")
    header.pack(fill="x", padx=12, pady=(10, 0))
    ctk.CTkLabel(
        header,
        text=f"{icon} {title}",
        text_color=c["muted"],
        font=fonts()["small"],
    ).pack(anchor="w")

    value = ctk.CTkLabel(
        f,
        text="—",
        font=font(22, "bold"),
        text_color=c["text"],
    )
    value.pack(anchor="w", padx=12, pady=(6, 12))
    return f, value


def confirm_destructive(
    root,
    title: str,
    message: str,
    *,
    confirm_text: str = "Sí, continuar",
    cancel_text: str = "Cancelar",
) -> bool:
    result = tk.StringVar(value="")
    c = colors()

    w = ctk.CTkToplevel(root)
    w.title(title)
    w.geometry("520x260")
    w.transient(root)
    w.grab_set()

    box = ctk.CTkFrame(w, fg_color=c["surface"])
    box.pack(fill="both", expand=True, padx=14, pady=14)

    ctk.CTkLabel(box, text="⚠️", font=font(44, "bold"), text_color=c["warning"]).pack(pady=(14, 0))
    ctk.CTkLabel(box, text=title, font=fonts()["h2"], text_color=c["text"]).pack(pady=(10, 6), padx=12)
    ctk.CTkLabel(
        box,
        text=message,
        font=fonts()["body"],
        text_color=c["muted"],
        wraplength=470,
        justify="center",
    ).pack(pady=(0, 12), padx=16)

    btns = ctk.CTkFrame(box, fg_color="transparent")
    btns.pack(fill="x", padx=12, pady=(4, 12))

    def cancel():
        result.set("no")
        w.destroy()

    def confirm():
        result.set("yes")
        w.destroy()

    ctk.CTkButton(
        btns,
        text=cancel_text,
        command=cancel,
        height=44,
        corner_radius=RADIUS_SM,
        font=font(13, "bold"),
        fg_color=c["surface2"],
        hover_color=c["surface2_hover"],
        text_color=c["text"],
        border_width=1,
        border_color=c["border"],
    ).pack(side="left", expand=True, fill="x", padx=(0, 8))

    ctk.CTkButton(
        btns,
        text=confirm_text,
        command=confirm,
        height=44,
        corner_radius=RADIUS_SM,
        font=font(13, "bold"),
        fg_color=c["danger"],
        hover_color=c["danger_hover"],
        text_color="#FFFFFF",
    ).pack(side="left", expand=True, fill="x", padx=(8, 0))

    w.bind("<Escape>", lambda _e: cancel())
    w.bind("<Return>", lambda _e: confirm())
    w.protocol("WM_DELETE_WINDOW", cancel)

    try:
        w.after(50, w.focus_force)
    except Exception:
        pass
    w.wait_variable(result)
    return result.get() == "yes"


def run_with_busy_cursor(root, fn):
    try:
        root.configure(cursor="watch")
        root.update_idletasks()
    except Exception:
        pass
    try:
        return fn()
    finally:
        try:
            root.configure(cursor="")
        except Exception:
            pass
