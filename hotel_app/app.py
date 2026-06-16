import shutil
from datetime import datetime

import customtkinter as ctk
from tkinter import TclError, messagebox
import traceback

from hotel_app.constants import BACKUP_DIR, DB_PATH
from hotel_app.db import Database
from hotel_app.session import UserSession
from hotel_app.ui.admin_settings import open_settings_dialog
from hotel_app.ui.login import login_flow
from hotel_app.ui.theme import apply_theme, apply_window_style, colors, font, fonts, style_tabview
from hotel_app.ui.widgets import danger_button, secondary_button
from hotel_app.ui.views.cashier_view import CashierViewMixin
from hotel_app.ui.views.calendar_view import CalendarViewMixin
from hotel_app.ui.views.checkin_view import CheckInViewMixin
from hotel_app.ui.views.checkout_view import CheckoutViewMixin
from hotel_app.ui.views.dashboard_view import DashboardViewMixin
from hotel_app.ui.views.guests_view import GuestsViewMixin
from hotel_app.ui.views.rooms_view import RoomsViewMixin


class HotelSystem(
    DashboardViewMixin,
    CheckInViewMixin,
    CheckoutViewMixin,
    RoomsViewMixin,
    CalendarViewMixin,
    GuestsViewMixin,
    CashierViewMixin,
):
    def _hide_tab_headers(self):
        try:
            header = getattr(self.tabview, "_segmented_button", None)
            if header is None:
                for w in self.tabview.winfo_children():
                    if w.__class__.__name__.lower().endswith("segmentedbutton"):
                        header = w
                        break
            if header is not None:
                for m in ("pack_forget", "grid_forget", "place_forget"):
                    try:
                        getattr(header, m)()
                    except Exception:
                        pass
        except Exception:
            pass

    def _select_tab(self, tab_key: str):
        c = colors()
        try:
            self.tabview.set(tab_key)
        except Exception:
            pass

        for key, btn in getattr(self, "sidebar_buttons", {}).items():
            if key == tab_key:
                try:
                    btn.configure(
                        fg_color=c["accent"],
                        hover_color=c["accent_hover"],
                        text_color=c["on_accent"],
                        border_width=1,
                        border_color=c["accent"],
                    )
                except Exception:
                    pass
            else:
                try:
                    btn.configure(
                        fg_color="transparent",
                        hover_color=c["surface_hover"],
                        text_color=c["muted"],
                        border_width=0,
                    )
                except Exception:
                    pass

    def __init__(self):
        self._ready = False
        db_probe = None
        appearance = "dark"
        try:
            db_probe = Database(DB_PATH)
            db_probe.migrate()
            appearance = db_probe.get_config("appearance_mode", "dark") or "dark"
        except Exception:
            appearance = "dark"
        finally:
            try:
                if db_probe is not None:
                    db_probe.close()
            except Exception:
                pass

        self.root = ctk.CTk()
        self.root.title("Sistema Hotelero")
        self.root.geometry("1200x700")
        apply_theme(appearance, self.root)
        apply_window_style(self.root)
        self.root.report_callback_exception = self._report_callback_exception

        self.db = Database(DB_PATH)
        self.db.migrate()
        self.conn = self.db.conn
        self.cursor = self.db.cursor

        self.session = self._login_flow()
        if not self.session:
            try:
                self.root.destroy()
            finally:
                try:
                    self.db.close()
                except Exception:
                    pass
                self.root = None
                self.db = None
            return
        self._ready = True

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.create_main_interface()

        self._schedule_backup()

    def _report_callback_exception(self, exc, val, tb):
        try:
            if isinstance(val, TclError):
                msg = str(val)
                if "bad window path name" in msg or "can't invoke \"focus\"" in msg or "application has been destroyed" in msg:
                    return
        except Exception:
            pass
        try:
            messagebox.showerror("Error", str(val))
        except Exception:
            pass
        try:
            traceback.print_exception(exc, val, tb)
        except Exception:
            pass

    def _on_close(self):
        try:
            self._create_backup_if_enabled()
        finally:
            self.db.close()
            self.root.destroy()

    def _login_flow(self) -> UserSession | None:
        hotel_nombre = self.db.get_config("hotel_nombre", "HOTEL") or "HOTEL"
        return login_flow(self.root, self.cursor, hotel_nombre)

    def create_main_interface(self):
        c = colors()
        self.hotel_nombre = self.db.get_config("hotel_nombre", "HOTEL") or "HOTEL"
        self.root.title(f"{self.hotel_nombre} - Sistema Hotelero")
        apply_window_style(self.root)

        layout = ctk.CTkFrame(self.root, fg_color="transparent")
        layout.pack(fill="both", expand=True)

        layout.grid_columnconfigure(0, weight=0)
        layout.grid_columnconfigure(1, weight=1)
        layout.grid_rowconfigure(0, weight=0)
        layout.grid_rowconfigure(1, weight=1)

        sidebar = ctk.CTkFrame(layout, width=220, corner_radius=0, fg_color=c["surface"])
        sidebar.grid(row=0, column=0, rowspan=2, sticky="nsw")
        sidebar.grid_propagate(False)

        header = ctk.CTkFrame(layout, height=64, corner_radius=0, fg_color=c["surface"])
        header.grid(row=0, column=1, sticky="new")

        header.grid_columnconfigure(0, weight=1)
        header.grid_columnconfigure(1, weight=0)

        left = ctk.CTkFrame(header, fg_color="transparent")
        left.grid(row=0, column=0, sticky="w", padx=16, pady=12)
        ctk.CTkLabel(
            left,
            text=f"🏨 {self.hotel_nombre}",
            font=fonts()["title"],
            text_color=c["text"],
        ).pack(side="left")

        right = ctk.CTkFrame(header, fg_color="transparent")
        right.grid(row=0, column=1, sticky="e", padx=16, pady=12)

        self.theme_switch = ctk.CTkSwitch(
            right,
            text="🌙/☀️",
            command=self._toggle_theme,
        )
        self.theme_switch.pack(side="left", padx=(0, 10))
        self.theme_switch.select() if ctk.get_appearance_mode().lower() == "dark" else self.theme_switch.deselect()

        ctk.CTkLabel(
            right,
            text=f"👤 {self.session.username} ({self.session.role})",
            text_color=c["muted"],
            font=font(13, "normal"),
        ).pack(side="left", padx=(0, 10))

        secondary_button(right, "⚙️ Config", self._open_settings_dialog).pack(side="left", padx=(0, 10))

        danger_button(right, "⎋ Salir", self._logout).pack(side="left")

        content = ctk.CTkFrame(layout, fg_color=c["bg"])
        content.grid(row=1, column=1, sticky="nsew")

        self.tabview = ctk.CTkTabview(content)
        self.tabview.pack(fill="both", expand=True, padx=10, pady=10)
        style_tabview(self.tabview)

        self.tab_keys = [
            ("🏠 Dashboard", "Dashboard"),
            ("📋 Check-In", "Check-In"),
            ("🚪 Check-Out", "Check-Out"),
            ("🛏️ Habitaciones", "Habitaciones"),
            ("📅 Calendario", "Calendario"),
            ("👥 Huéspedes", "Huéspedes"),
            ("💰 Caja/Reportes", "Caja/Reportes"),
        ]

        for key, _ in self.tab_keys:
            self.tabview.add(key)

        self._hide_tab_headers()
        try:
            self.root.after(25, self._hide_tab_headers)
            self.root.after(250, self._hide_tab_headers)
        except Exception:
            pass

        brand = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=12, pady=(18, 10))
        ctk.CTkLabel(brand, text=self.hotel_nombre, font=font(16, "bold"), text_color=c["text"]).pack(anchor="w")
        ctk.CTkLabel(brand, text="Sistema Hotelero", font=font(12, "normal"), text_color=c["muted"]).pack(anchor="w")

        ctk.CTkLabel(sidebar, text="NAVEGACIÓN", font=font(12, "bold"), text_color=c["muted"]).pack(
            anchor="w", padx=12, pady=(6, 8)
        )

        self.sidebar_buttons = {}
        for key, label in self.tab_keys:
            btn = ctk.CTkButton(
                sidebar,
                text=label,
                anchor="w",
                height=44,
                fg_color="transparent",
                hover_color=c["surface_hover"],
                text_color=c["muted"],
                corner_radius=12,
                command=lambda k=key: self._select_tab(k),
            )
            btn.pack(fill="x", padx=12, pady=4)
            self.sidebar_buttons[key] = btn

        self._select_tab(self.tab_keys[0][0])

        self.create_dashboard_tab()
        self.create_checkin_tab()
        self.create_checkout_tab()
        self.create_rooms_tab()
        self.create_calendar_tab()
        self.create_guests_tab()
        self.create_cashier_tab()

        self._refresh_all()

    def _refresh_all(self):
        try:
            self.refresh_available_rooms()
        except Exception:
            pass
        try:
            self.refresh_checkout_list()
        except Exception:
            pass
        try:
            self.refresh_rooms_list()
        except Exception:
            pass
        try:
            self.refresh_guests_list()
        except Exception:
            pass
        try:
            self.refresh_cashier()
        except Exception:
            pass
        try:
            self.refresh_dashboard()
        except Exception:
            pass
        try:
            self.refresh_calendar()
        except Exception:
            pass

    def _toggle_theme(self):
        current = ctk.get_appearance_mode().lower()
        new_mode = "light" if current == "dark" else "dark"
        apply_theme(new_mode, self.root)
        self.db.set_config("appearance_mode", new_mode)
        try:
            self.theme_switch.select() if new_mode == "dark" else self.theme_switch.deselect()
        except Exception:
            pass
        try:
            for child in list(self.root.winfo_children()):
                child.destroy()
            self.create_main_interface()
        except Exception:
            pass

    def _logout(self):
        if not messagebox.askyesno("Confirmar", "¿Desea cerrar la sesión?"):
            return
        for child in list(self.root.winfo_children()):
            child.destroy()
        self.session = self._login_flow()
        if not self.session:
            self._on_close()
            return
        self.create_main_interface()

    def _open_settings_dialog(self):
        open_settings_dialog(
            root=self.root,
            db=self.db,
            cursor=self.cursor,
            session=self.session,
            on_logout=self._logout,
            create_backup=self._create_backup_if_enabled,
        )

    def _create_backup_if_enabled(self):
        enabled = self.db.get_config("backup_enabled", "1")
        if enabled != "1":
            return
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        self.db.commit()
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dst = BACKUP_DIR / f"hotel_backup_{stamp}.db"
        shutil.copy2(DB_PATH, dst)

    def _schedule_backup(self):
        try:
            self._create_backup_if_enabled()
        except Exception:
            pass
        self.root.after(6 * 60 * 60 * 1000, self._schedule_backup)

    def run(self):
        if not getattr(self, "_ready", False):
            return
        if self.root is None:
            return
        try:
            if not bool(self.root.winfo_exists()):
                return
        except Exception:
            return
        try:
            self.root.mainloop()
        except TclError:
            pass
        finally:
            try:
                if self.db is not None:
                    self.db.close()
            except Exception:
                pass
