#!/usr/bin/env python3
"""Daily checklist — themed Tkinter GUI with streaks, hover feedback, and reminder settings."""

import tkinter as tk
import tkinter.font as tkfont
from datetime import date, datetime
from tkinter import ttk

from db import (
    add_or_restore_task,
    connect,
    ensure_today_rows,
    get_setting,
    get_streak,
    get_today,
    init_db,
    set_done_task,
    set_setting,
    today_key,
)

# ----------------------------- themes -----------------------------

THEMES = {
    "light": {
        "bg": "#f3f4f6",
        "card": "#ffffff",
        "card_border": "#e5e7eb",
        "row_hover": "#f9fafb",
        "fg": "#111827",
        "muted": "#6b7280",
        "accent": "#2563eb",
        "accent_hover": "#1d4ed8",
        "accent_fg": "#ffffff",
        "done_fg": "#9ca3af",
        "check_border": "#9ca3af",
        "check_mark": "#ffffff",
        "entry_bg": "#ffffff",
        "entry_border": "#d1d5db",
        "entry_focus": "#2563eb",
        "scroll_thumb": "#cbd5e1",
        "scroll_thumb_hover": "#94a3b8",
        "danger": "#dc2626",
        "success": "#16a34a",
        "banner_bg": "#dcfce7",
        "banner_fg": "#166534",
        "progress_track": "#e5e7eb",
        "progress_fill": "#2563eb",
        "streak_fg": "#d97706",
    },
    "dark": {
        "bg": "#0f172a",
        "card": "#1e293b",
        "card_border": "#334155",
        "row_hover": "#273449",
        "fg": "#f8fafc",
        "muted": "#94a3b8",
        "accent": "#3b82f6",
        "accent_hover": "#60a5fa",
        "accent_fg": "#ffffff",
        "done_fg": "#64748b",
        "check_border": "#64748b",
        "check_mark": "#ffffff",
        "entry_bg": "#111827",
        "entry_border": "#334155",
        "entry_focus": "#3b82f6",
        "scroll_thumb": "#334155",
        "scroll_thumb_hover": "#475569",
        "danger": "#f87171",
        "success": "#4ade80",
        "banner_bg": "#14532d",
        "banner_fg": "#bbf7d0",
        "progress_track": "#334155",
        "progress_fill": "#3b82f6",
        "streak_fg": "#fbbf24",
    },
}


# ----------------------------- drawing -----------------------------

def rounded_rect(canvas, x0, y0, x1, y1, radius, **kwargs):
    r = min(radius, (x1 - x0) / 2, (y1 - y0) / 2)
    points = [
        x0 + r, y0,
        x1 - r, y0,
        x1, y0,
        x1, y0 + r,
        x1, y1 - r,
        x1, y1,
        x1 - r, y1,
        x0 + r, y1,
        x0, y1,
        x0, y1 - r,
        x0, y0 + r,
        x0, y0,
    ]
    return canvas.create_polygon(points, smooth=True, splinesteps=12, **kwargs)


# ----------------------------- task row -----------------------------

class TaskRow(tk.Canvas):
    HEIGHT = 52

    def __init__(self, parent, app, task_id, name, done, streak):
        super().__init__(
            parent,
            height=self.HEIGHT,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            bg=app.palette["bg"],
        )
        self.app = app
        self.task_id = task_id
        self.name = name
        self.done = bool(done)
        self.streak = streak
        self._hover = False
        self._hover_delete = False

        self.bind("<Configure>", lambda e: self.redraw())
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

    def redraw(self):
        p = self.app.palette
        self.delete("all")
        self.configure(bg=p["bg"])

        w = max(self.winfo_width(), 140)
        h = self.HEIGHT
        cy = h / 2
        row_bg = p["row_hover"] if self._hover else p["card"]

        rounded_rect(
            self, 2, 3, w - 2, h - 3, 10,
            fill=row_bg, outline=p["card_border"], width=1,
        )

        box = 20
        cx = 22
        x0, y0 = cx - box / 2, cy - box / 2
        x1, y1 = cx + box / 2, cy + box / 2

        if self.done:
            rounded_rect(self, x0, y0, x1, y1, 5, fill=p["accent"], outline=p["accent"], width=1)
            self.create_line(
                x0 + 5, cy, x0 + 9, cy + 4, x0 + 15, cy - 4,
                fill=p["check_mark"], width=2.2, capstyle="round", joinstyle="round",
            )
        else:
            rounded_rect(self, x0, y0, x1, y1, 5, fill=row_bg, outline=p["check_border"], width=1.5)

        fill = p["done_fg"] if self.done else p["fg"]
        font = self.app.done_font if self.done else self.app.normal_font
        self.create_text(46, cy, text=self.name, anchor="w", fill=fill, font=font)

        if self.streak > 0:
            self.create_text(
                w - 46, cy,
                text=f"🔥 {self.streak}",
                anchor="e",
                fill=p["streak_fg"],
                font=self.app.small_bold_font,
            )

        del_color = p["danger"] if self._hover_delete else p["muted"]
        self.create_text(
            w - 22, cy, text="✕", anchor="center",
            fill=del_color, font=self.app.small_font,
        )

    def _on_motion(self, event):
        hover_delete = event.x >= self.winfo_width() - 40
        if not self._hover or hover_delete != self._hover_delete:
            self._hover = True
            self._hover_delete = hover_delete
            self.redraw()

    def _on_leave(self, _event):
        if self._hover:
            self._hover = False
            self._hover_delete = False
            self.redraw()

    def _on_click(self, event):
        if event.x >= self.winfo_width() - 40:
            self.app.delete_task(self.task_id)
        else:
            self.app.toggle_task(self)


# ----------------------------- app -----------------------------

class ChecklistGUI(tk.Tk):
    PLACEHOLDER = "Add a task and press Enter…"

    def __init__(self):
        super().__init__()
        self.title("Daily Checklist")
        self.geometry("460x600")
        self.minsize(380, 480)

        self.conn = connect()
        init_db(self.conn)
        ensure_today_rows(self.conn)

        self.theme_name = get_setting(self.conn, "theme", "light")
        if self.theme_name not in THEMES:
            self.theme_name = "light"
        self._reminder_time = get_setting(self.conn, "reminder_time", "08:00")

        self.rows: list[TaskRow] = []
        self.empty_label: tk.Label | None = None
        self._current_day = today_key()
        self._placeholder_active = True
        self._snack_after = None
        self._snack_task_id = None

        self._progress_current = 0.0
        self._progress_target = 0
        self._progress_max = 1
        self._progress_animating = False

        self._init_fonts()
        self.style = ttk.Style(self)
        self.style.theme_use("clam")

        self._build_layout()
        self.apply_theme()
        self.refresh(animate_stats=False)

        self.bind_all("<MouseWheel>", self._on_mousewheel)
        self.bind("<Control-d>", lambda e: self.toggle_theme())
        self.bind("<Control-D>", lambda e: self.toggle_theme())
        self.bind("<Control-n>", lambda e: self._focus_entry())
        self.bind("<Control-N>", lambda e: self._focus_entry())
        self.bind("<F5>", lambda e: self.refresh(animate_stats=False))

        self.after(30_000, self._check_day_rollover)

    @property
    def palette(self):
        return THEMES[self.theme_name]

    def _init_fonts(self):
        try:
            family = tkfont.nametofont("TkDefaultFont").actual("family")
        except Exception:
            family = "Segoe UI"
        self.normal_font = tkfont.Font(family=family, size=11)
        self.done_font = tkfont.Font(family=family, size=11, overstrike=True)
        self.date_font = tkfont.Font(family=family, size=16, weight="bold")
        self.small_font = tkfont.Font(family=family, size=9)
        self.small_bold_font = tkfont.Font(family=family, size=9, weight="bold")
        self.button_font = tkfont.Font(family=family, size=10, weight="bold")
        self.count_font = tkfont.Font(family=family, size=10)

    # ---------- layout ----------

    def _build_layout(self):
        self.container = tk.Frame(self, padx=18, pady=16)
        self.container.pack(fill="both", expand=True)
        self.container.columnconfigure(0, weight=1)
        self.container.rowconfigure(3, weight=1)

        # Header
        self.header = tk.Frame(self.container)
        self.header.grid(row=0, column=0, sticky="ew")
        self.header.columnconfigure(0, weight=1)

        self.date_label = tk.Label(self.header, font=self.date_font)
        self.date_label.grid(row=0, column=0, sticky="w")

        self.theme_btn = tk.Button(
            self.header,
            relief="flat",
            bd=0,
            padx=10,
            pady=4,
            cursor="hand2",
            font=self.small_bold_font,
            command=self.toggle_theme,
            highlightthickness=0,
        )
        self.theme_btn.grid(row=0, column=2, sticky="e", padx=(8, 0))
        self.theme_btn.bind("<Enter>", lambda e: self.theme_btn.configure(bg=self.palette["row_hover"]))
        self.theme_btn.bind("<Leave>", lambda e: self.theme_btn.configure(bg=self.palette["card"]))

        self.count_label = tk.Label(self.header, font=self.count_font)
        self.count_label.grid(row=0, column=1, sticky="e")

        # Progress bar
        self.progress_canvas = tk.Canvas(self.container, height=12, highlightthickness=0, bd=0)
        self.progress_canvas.grid(row=1, column=0, sticky="ew", pady=(6, 10))
        self.progress_canvas.bind("<Configure>", lambda e: self._draw_progress())

        # Celebration banner
        self.banner = tk.Frame(self.container)
        self.banner.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        self.banner_label = tk.Label(self.banner, font=self.small_bold_font, anchor="w")
        self.banner_label.pack(fill="x", padx=12, pady=8)
        self.banner.grid_remove()

        # Scrollable list
        list_wrap = tk.Frame(self.container)
        list_wrap.grid(row=3, column=0, sticky="nsew")
        list_wrap.columnconfigure(0, weight=1)
        list_wrap.rowconfigure(0, weight=1)

        self.list_canvas = tk.Canvas(list_wrap, highlightthickness=0, bd=0)
        self.list_canvas.grid(row=0, column=0, sticky="nsew")

        self.scrollbar = ttk.Scrollbar(list_wrap, orient="vertical", command=self.list_canvas.yview)
        self.scrollbar.grid(row=0, column=1, sticky="ns", padx=(4, 0))
        self.list_canvas.configure(yscrollcommand=self.scrollbar.set)

        self.list_frame = tk.Frame(self.list_canvas)
        self._list_window = self.list_canvas.create_window((0, 0), window=self.list_frame, anchor="nw")

        self.list_frame.bind(
            "<Configure>",
            lambda e: self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all")),
        )
        self.list_canvas.bind(
            "<Configure>",
            lambda e: self.list_canvas.itemconfigure(self._list_window, width=e.width),
        )

        # Undo snackbar
        self.snack = tk.Frame(self.container, highlightthickness=1, bd=0)
        self.snack.grid(row=4, column=0, sticky="ew", pady=(8, 0))
        self.snack.columnconfigure(0, weight=1)

        self.snack_label = tk.Label(self.snack, font=self.small_font, anchor="w")
        self.snack_label.grid(row=0, column=0, sticky="ew", padx=(12, 8), pady=6)

        self.undo_btn = tk.Button(
            self.snack,
            text="Undo",
            relief="flat",
            bd=0,
            padx=10,
            pady=4,
            cursor="hand2",
            font=self.small_bold_font,
            command=self.undo_delete,
            highlightthickness=0,
        )
        self.undo_btn.grid(row=0, column=1, sticky="e", padx=(0, 8))
        self.undo_btn.bind("<Enter>", lambda e: self.undo_btn.configure(bg=self.palette["row_hover"]))
        self.undo_btn.bind("<Leave>", lambda e: self.undo_btn.configure(bg=self.palette["card"]))
        self.snack.grid_remove()

        # Add-task row
        self.add_row = tk.Frame(self.container)
        self.add_row.grid(row=5, column=0, sticky="ew", pady=(12, 0))
        self.add_row.columnconfigure(0, weight=1)

        self.entry = tk.Entry(
            self.add_row,
            relief="flat",
            highlightthickness=1,
            font=self.normal_font,
            insertwidth=2,
        )
        self.entry.grid(row=0, column=0, sticky="ew", ipady=6)
        self.entry.bind("<Return>", self._on_add)
        self.entry.bind("<FocusIn>", self._on_entry_focus_in)
        self.entry.bind("<FocusOut>", self._on_entry_focus_out)
        self.entry.bind("<Escape>", lambda e: self.entry.delete(0, "end"))
        self.entry.insert(0, self.PLACEHOLDER)

        self.add_btn = tk.Button(
            self.add_row,
            text="Add task",
            relief="flat",
            bd=0,
            padx=14,
            pady=8,
            cursor="hand2",
            font=self.button_font,
            command=self._on_add,
            highlightthickness=0,
        )
        self.add_btn.grid(row=0, column=1, sticky="ns", padx=(8, 0))
        self.add_btn.bind("<Enter>", lambda e: self.add_btn.configure(bg=self.palette["accent_hover"]))
        self.add_btn.bind("<Leave>", lambda e: self.add_btn.configure(bg=self.palette["accent"]))

        # Footer: reminder time + shortcuts
        self.footer = tk.Frame(self.container)
        self.footer.grid(row=6, column=0, sticky="ew", pady=(8, 0))
        self.footer.columnconfigure(1, weight=1)

        self.reminder_btn = tk.Button(
            self.footer,
            relief="flat",
            bd=0,
            padx=8,
            pady=2,
            cursor="hand2",
            font=self.small_bold_font,
            command=self.open_reminder_dialog,
            highlightthickness=0,
        )
        self.reminder_btn.grid(row=0, column=0, sticky="w")
        self.reminder_btn.bind(
            "<Enter>",
            lambda e: self.reminder_btn.configure(bg=self.palette["row_hover"]),
        )
        self.reminder_btn.bind(
            "<Leave>",
            lambda e: self.reminder_btn.configure(bg=self.palette["card"]),
        )

        self.hint = tk.Label(
            self.footer,
            text="Ctrl+N add  ·  Ctrl+D theme  ·  F5 refresh",
            font=self.small_font,
            anchor="e",
        )
        self.hint.grid(row=0, column=1, sticky="e")

    # ---------- theme ----------

    def toggle_theme(self):
        self.theme_name = "dark" if self.theme_name == "light" else "light"
        set_setting(self.conn, "theme", self.theme_name)
        self.apply_theme()

    def apply_theme(self):
        p = self.palette
        self.configure(bg=p["bg"])
        self.container.configure(bg=p["bg"])
        self.header.configure(bg=p["bg"])
        self.date_label.configure(bg=p["bg"], fg=p["fg"])
        self.count_label.configure(bg=p["bg"], fg=p["muted"])
        self.theme_btn.configure(
            bg=p["card"],
            fg=p["fg"],
            activebackground=p["row_hover"],
            activeforeground=p["fg"],
            text="☀️ Light" if self.theme_name == "dark" else "🌙 Dark",
        )
        self.progress_canvas.configure(bg=p["bg"])
        self._draw_progress()

        self.banner.configure(bg=p["banner_bg"])
        self.banner_label.configure(bg=p["banner_bg"], fg=p["banner_fg"])

        self.list_canvas.configure(bg=p["bg"])
        self.list_frame.configure(bg=p["bg"])
        if self.empty_label is not None:
            self.empty_label.configure(bg=p["bg"], fg=p["muted"])

        self.snack.configure(bg=p["card"], highlightbackground=p["card_border"])
        self.snack_label.configure(bg=p["card"], fg=p["fg"])
        self.undo_btn.configure(
            bg=p["card"],
            fg=p["accent"],
            activebackground=p["row_hover"],
            activeforeground=p["accent_hover"],
        )

        self.add_row.configure(bg=p["bg"])
        self.entry.configure(
            bg=p["entry_bg"],
            fg=(p["muted"] if self._placeholder_active else p["fg"]),
            insertbackground=p["fg"],
            highlightbackground=p["entry_border"],
            highlightcolor=p["entry_focus"],
        )
        self.add_btn.configure(
            bg=p["accent"],
            fg=p["accent_fg"],
            activebackground=p["accent_hover"],
            activeforeground=p["accent_fg"],
        )

        self.footer.configure(bg=p["bg"])
        self.reminder_btn.configure(
            bg=p["card"],
            fg=p["accent"],
            activebackground=p["row_hover"],
            activeforeground=p["accent_hover"],
            text=f"⏰ {self._reminder_time}",
        )
        self.hint.configure(bg=p["bg"], fg=p["muted"])

        self.style.configure(
            "Vertical.TScrollbar",
            troughcolor=p["bg"],
            background=p["scroll_thumb"],
            bordercolor=p["bg"],
            arrowcolor=p["muted"],
            darkcolor=p["scroll_thumb"],
            lightcolor=p["scroll_thumb"],
            relief="flat",
            arrowsize=10,
            width=10,
        )
        self.style.map("Vertical.TScrollbar", background=[("active", p["scroll_thumb_hover"])])

        for row in self.rows:
            row.redraw()

    # ---------- data / refresh ----------

    def refresh(self, animate_stats: bool = False):
        self.date_label.configure(text=date.today().strftime("%A, %d %b %Y"))

        for row in self.rows:
            row.destroy()
        self.rows.clear()

        if self.empty_label is not None:
            self.empty_label.destroy()
            self.empty_label = None

        rows = get_today(self.conn)
        p = self.palette

        if not rows:
            self.empty_label = tk.Label(
                self.list_frame,
                text="No tasks yet — add one below.",
                bg=p["bg"],
                fg=p["muted"],
                font=self.normal_font,
            )
            self.empty_label.pack(anchor="w", pady=16, padx=6)
        else:
            for r in rows:
                streak = get_streak(self.conn, r["task_id"])
                row = TaskRow(
                    self.list_frame,
                    self,
                    r["task_id"],
                    r["name"],
                    r["done"],
                    streak,
                )
                row.pack(fill="x", padx=2, pady=4)
                self.rows.append(row)

        self.update_stats(animate=animate_stats)

    def update_stats(self, animate: bool = True):
        rows = get_today(self.conn)
        total = len(rows)
        done = sum(1 for r in rows if r["done"])
        pct = round(done / total * 100) if total else 0

        self.count_label.configure(text=f"{done}/{total} done · {pct}%")

        self._progress_max = max(total, 1)
        self._progress_target = done

        if animate:
            if not self._progress_animating:
                self._progress_animating = True
                self._animate_progress()
        else:
            self._progress_current = float(done)
            self._progress_animating = False
            self._draw_progress()

        if total > 0 and done == total:
            self.banner_label.configure(text=f"🎉 All done for today — {done}/{total} complete!")
            self.banner.grid()
        else:
            self.banner.grid_remove()

    # ---------- progress animation ----------

    def _draw_progress(self):
        p = self.palette
        c = self.progress_canvas
        c.delete("all")
        c.configure(bg=p["bg"])

        w = max(c.winfo_width(), 10)
        h = 12

        rounded_rect(c, 1, 2, w - 1, h - 2, 4, fill=p["progress_track"], outline="")

        ratio = 0.0
        if self._progress_max > 0:
            ratio = min(max(self._progress_current / self._progress_max, 0.0), 1.0)

        if ratio > 0:
            fill_w = max((w - 4) * ratio, 6)
            complete = self._progress_target >= self._progress_max and self._progress_target > 0
            fill_color = p["success"] if complete else p["progress_fill"]
            rounded_rect(
                c, 2, 2, min(w - 2, 2 + fill_w), h - 2, 4,
                fill=fill_color, outline="",
            )

    def _animate_progress(self):
        if abs(self._progress_current - self._progress_target) < 0.02:
            self._progress_current = float(self._progress_target)
            self._draw_progress()
            self._progress_animating = False
            return

        self._progress_current += (self._progress_target - self._progress_current) * 0.25
        self._draw_progress()
        self.after(16, self._animate_progress)

    # ---------- actions ----------

    def toggle_task(self, row: TaskRow):
        new_val = 0 if row.done else 1
        set_done_task(self.conn, row.task_id, new_val)
        row.done = bool(new_val)
        row.streak = get_streak(self.conn, row.task_id)
        row.redraw()
        self.update_stats(animate=True)

    def delete_task(self, task_id: int):
        row = next((r for r in self.rows if r.task_id == task_id), None)
        name = row.name if row else "task"
        self.conn.execute("UPDATE tasks SET active = 0 WHERE id = ?", (task_id,))
        self.conn.commit()
        self.refresh(animate_stats=True)
        self._show_snack(f"Removed “{name}”", task_id)

    def undo_delete(self):
        if self._snack_task_id is None:
            return
        self.conn.execute("UPDATE tasks SET active = 1 WHERE id = ?", (self._snack_task_id,))
        self.conn.commit()
        ensure_today_rows(self.conn)
        self._hide_snack()
        self.refresh(animate_stats=True)

    def _show_snack(self, text: str, task_id: int):
        self._snack_task_id = task_id
        self.snack_label.configure(text=text)
        self.snack.grid()
        if self._snack_after:
            self.after_cancel(self._snack_after)
        self._snack_after = self.after(6000, self._hide_snack)

    def _hide_snack(self):
        self.snack.grid_remove()
        self._snack_after = None
        self._snack_task_id = None

    # ---------- entry / add ----------

    def _focus_entry(self):
        self.entry.focus_set()

    def _on_entry_focus_in(self, _event):
        if self._placeholder_active:
            self.entry.delete(0, "end")
            self._placeholder_active = False
            self.entry.configure(fg=self.palette["fg"])

    def _on_entry_focus_out(self, _event):
        if not self.entry.get().strip():
            self._placeholder_active = True
            self.entry.delete(0, "end")
            self.entry.insert(0, self.PLACEHOLDER)
            self.entry.configure(fg=self.palette["muted"])

    def _on_add(self, _event=None):
        if self._placeholder_active:
            self.entry.focus_set()
            return

        name = self.entry.get().strip()
        if not name:
            return

        if add_or_restore_task(self.conn, name):
            self.entry.delete(0, "end")
            ensure_today_rows(self.conn)
            self.refresh(animate_stats=True)
            self.entry.focus_set()
        else:
            self.bell()
            self.entry.configure(highlightcolor=self.palette["danger"])
            self.after(
                700,
                lambda: self.entry.configure(highlightcolor=self.palette["entry_focus"])
                if self.entry.winfo_exists()
                else None,
            )

    # ---------- reminder settings ----------

    def open_reminder_dialog(self):
        hour, minute = self._parse_reminder(self._reminder_time)
        ReminderDialog(self, hour, minute)

    @staticmethod
    def _parse_reminder(value: str) -> tuple[int, int]:
        try:
            h, m = value.strip().split(":")
            h, m = int(h), int(m)
            if 0 <= h <= 23 and 0 <= m <= 59:
                return h, m
        except Exception:
            pass
        return 8, 0

    def save_reminder_time(self, hour: int, minute: int) -> str:
        value = f"{hour:02d}:{minute:02d}"
        set_setting(self.conn, "reminder_time", value)
        self._reminder_time = value

        now = datetime.now()
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if target > now and get_setting(self.conn, "last_reminder_day", "") == today_key():
            set_setting(self.conn, "last_reminder_day", "")

        self.apply_theme()
        return value

    def send_test_toast(self) -> tuple[bool, str]:
        try:
            from notifier import build_pending_message, send_toast
            body, pending_count, total = build_pending_message(self.conn)
            if total == 0:
                send_toast("Daily Checklist", "No tasks yet — add one in the GUI.")
            elif pending_count == 0:
                send_toast("Daily Checklist", f"🎉 All done today ({total}/{total})!")
            else:
                send_toast("Daily Checklist", body)
            return True, "Test toast sent."
        except Exception as exc:
            return False, f"Could not send toast: {exc}"

    # ---------- events ----------

    def _on_mousewheel(self, event):
        self.list_canvas.yview_scroll(int(-event.delta / 120), "units")

    def _check_day_rollover(self):
        if today_key() != self._current_day:
            self._current_day = today_key()
            ensure_today_rows(self.conn)
            self.refresh(animate_stats=False)
        self.after(30_000, self._check_day_rollover)


# ----------------------------- reminder dialog -----------------------------

class ReminderDialog(tk.Toplevel):
    def __init__(self, app: ChecklistGUI, hour: int, minute: int):
        super().__init__(app)
        self.app = app
        self.title("Reminder Time")
        self.resizable(False, False)
        self.transient(app)
        self.grab_set()
        self.configure(bg=app.palette["bg"])

        p = app.palette

        wrap = tk.Frame(self, bg=p["bg"], padx=18, pady=14)
        wrap.pack(fill="both", expand=True)

        tk.Label(
            wrap,
            text="Daily reminder time",
            bg=p["bg"],
            fg=p["fg"],
            font=app.date_font,
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            wrap,
            text="24-hour format · background notifier picks it up automatically",
            bg=p["bg"],
            fg=p["muted"],
            font=app.small_font,
            anchor="w",
        ).pack(fill="x", pady=(2, 12))

        row = tk.Frame(wrap, bg=p["bg"])
        row.pack(fill="x")

        spin_cfg = dict(
            font=app.normal_font,
            width=3,
            justify="center",
            relief="flat",
            highlightthickness=1,
            bg=p["entry_bg"],
            fg=p["fg"],
            buttonbackground=p["card"],
            insertbackground=p["fg"],
            highlightbackground=p["entry_border"],
            highlightcolor=p["entry_focus"],
        )

        self.hour_var = tk.StringVar(value=f"{hour:02d}")
        self.minute_var = tk.StringVar(value=f"{minute:02d}")

        self.hour_spin = tk.Spinbox(
            row, from_=0, to=23, textvariable=self.hour_var, format="%02.0f", **spin_cfg
        )
        self.hour_spin.pack(side="left")

        tk.Label(
            row, text=":", bg=p["bg"], fg=p["fg"], font=app.normal_font
        ).pack(side="left", padx=4)

        self.minute_spin = tk.Spinbox(
            row, from_=0, to=59, textvariable=self.minute_var, format="%02.0f", **spin_cfg
        )
        self.minute_spin.pack(side="left")

        self.status = tk.Label(
            wrap, text="", bg=p["bg"], fg=p["muted"], font=app.small_font, anchor="w"
        )
        self.status.pack(fill="x", pady=(12, 8))

        btns = tk.Frame(wrap, bg=p["bg"])
        btns.pack(fill="x")

        def make_btn(text, bg, fg, hover_bg, cmd):
            b = tk.Button(
                btns,
                text=text,
                relief="flat",
                bd=0,
                padx=12,
                pady=5,
                cursor="hand2",
                font=app.small_bold_font,
                bg=bg,
                fg=fg,
                activebackground=hover_bg,
                activeforeground=fg,
                command=cmd,
                highlightthickness=0,
            )
            b.bind("<Enter>", lambda e: b.configure(bg=hover_bg))
            b.bind("<Leave>", lambda e: b.configure(bg=bg))
            return b

        self.save_btn = make_btn(
            "Save", p["accent"], p["accent_fg"], p["accent_hover"], self._on_save
        )
        self.save_btn.pack(side="left")

        self.test_btn = make_btn(
            "Send test toast", p["card"], p["fg"], p["row_hover"], self._on_test
        )
        self.test_btn.pack(side="left", padx=(8, 0))

        self.close_btn = make_btn(
            "Close", p["card"], p["muted"], p["row_hover"], self.destroy
        )
        self.close_btn.pack(side="right")

        self.bind("<Return>", lambda e: self._on_save())
        self.bind("<Escape>", lambda e: self.destroy())
        self.hour_spin.focus_set()
        self.hour_spin.selection_range(0, "end")

        self.update_idletasks()
        x = app.winfo_rootx() + (app.winfo_width() - self.winfo_width()) // 2
        y = app.winfo_rooty() + (app.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")

    def _read_time(self) -> tuple[int, int] | None:
        try:
            h = int(self.hour_var.get())
            m = int(self.minute_var.get())
            if 0 <= h <= 23 and 0 <= m <= 59:
                return h, m
        except ValueError:
            pass
        self.status.configure(
            text="Enter hour 0–23 and minute 0–59.",
            fg=self.app.palette["danger"],
        )
        return None

    def _on_save(self):
        parsed = self._read_time()
        if not parsed:
            return
        h, m = parsed
        value = self.app.save_reminder_time(h, m)
        self.status.configure(
            text=f"Saved {value}. Background notifier will use it within 30s.",
            fg=self.app.palette["success"],
        )

    def _on_test(self):
        ok, msg = self.app.send_test_toast()
        self.status.configure(
            text=msg,
            fg=self.app.palette["success"] if ok else self.app.palette["danger"],
        )


def main() -> None:
    ChecklistGUI().mainloop()


if __name__ == "__main__":
    main()