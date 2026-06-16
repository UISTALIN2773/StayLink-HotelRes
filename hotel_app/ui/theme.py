import customtkinter as ctk
from tkinter import ttk


RADIUS_SM = 12
RADIUS_MD = 16
RADIUS_LG = 20


def spacing(token: str) -> int:
    values = {"xs": 6, "sm": 10, "md": 14, "lg": 18, "xl": 24}
    return values.get(token, 12)


def is_dark() -> bool:
    return ctk.get_appearance_mode().lower() == "dark"


def colors() -> dict[str, str]:
    if is_dark():
        return {
            "bg": "#0B0F14",
            "surface": "#0F1722",
            "surface_hover": "#152233",
            "surface2": "#132033",
            "surface2_hover": "#1A2B43",
            "border": "#1F2C3E",
            "text": "#EAF0FF",
            "muted": "#A9B4C8",
            "accent": "#4F8CFF",
            "accent_hover": "#3D7BFF",
            "on_accent": "#08121F",
            "success": "#2AD17D",
            "warning": "#FFCC4D",
            "danger": "#FF5A6E",
            "danger_hover": "#FF3D55",
        }
    return {
        "bg": "#F6F7FB",
        "surface": "#FFFFFF",
        "surface_hover": "#F2F5FB",
        "surface2": "#F2F5FB",
        "surface2_hover": "#E9EEF8",
        "border": "#D9E1F2",
        "text": "#0E1626",
        "muted": "#5F6B84",
        "accent": "#2E6BFF",
        "accent_hover": "#245BFF",
        "on_accent": "#FFFFFF",
        "success": "#0FAE6B",
        "warning": "#B87500",
        "danger": "#E03A4F",
        "danger_hover": "#C92E42",
    }


def font(size: int, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family="Segoe UI", size=size, weight=weight)


def fonts() -> dict[str, ctk.CTkFont]:
    return {
        "title": font(22, "bold"),
        "h1": font(18, "bold"),
        "h2": font(16, "bold"),
        "body": font(14, "normal"),
        "small": font(12, "normal"),
    }


def apply_ttk_style(master=None):
    if master is None:
        return
    c = colors()
    try:
        style = ttk.Style(master)
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure(
            "Treeview",
            background=c["surface"],
            fieldbackground=c["surface"],
            foreground=c["text"],
            bordercolor=c["border"],
            lightcolor=c["border"],
            darkcolor=c["border"],
            rowheight=28,
        )
        style.map(
            "Treeview",
            background=[("selected", c["accent"])],
            foreground=[("selected", c["on_accent"])],
        )
        style.configure(
            "Treeview.Heading",
            background=c["surface2"],
            foreground=c["text"],
            relief="flat",
        )
        style.map("Treeview.Heading", background=[("active", c["surface2_hover"])])
    except Exception:
        pass


def apply_theme(mode: str, master=None):
    ctk.set_appearance_mode(mode)
    try:
        ctk.set_default_color_theme("dark-blue" if mode.lower() == "dark" else "blue")
    except Exception:
        pass
    if master is not None:
        try:
            if bool(master.winfo_exists()):
                apply_ttk_style(master)
        except Exception:
            pass


def apply_window_style(window):
    c = colors()
    try:
        window.configure(fg_color=c["bg"])
    except Exception:
        pass
    try:
        window.option_add("*Font", "{Segoe UI} 10")
    except Exception:
        pass


def style_tabview(tabview: ctk.CTkTabview):
    c = colors()
    try:
        tabview.configure(
            fg_color=c["bg"],
            segmented_button_fg_color=c["surface"],
            segmented_button_selected_color=c["surface2"],
            segmented_button_selected_hover_color=c["surface2_hover"],
            segmented_button_unselected_color=c["surface"],
            segmented_button_unselected_hover_color=c["surface_hover"],
            text_color=c["text"],
            text_color_disabled=c["muted"],
            corner_radius=RADIUS_MD,
        )
    except Exception:
        pass


def style_textbox(textbox: ctk.CTkTextbox):
    c = colors()
    try:
        textbox.configure(
            fg_color=c["surface2"],
            text_color=c["text"],
            border_color=c["border"],
            border_width=1,
            corner_radius=RADIUS_SM,
            font=fonts()["small"],
        )
    except Exception:
        pass


def canvas_bg() -> str:
    return colors()["bg"]
