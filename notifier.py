#!/usr/bin/env python3
"""Daily checklist — Windows toast notifications + daily scheduler + catch-up."""

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

from winotify import Notification, audio

from db import (
    connect,
    ensure_today_rows,
    get_setting,
    get_today,
    init_db,
    set_setting,
    today_key,
)

DEFAULT_REMINDER_TIME = "08:00"
CHECK_INTERVAL_SECONDS = 30
APP_ID = "Daily Checklist"


def gui_launch_command() -> str:
    """Command Windows runs when the toast is clicked."""
    gui_path = Path(__file__).resolve().parent / "checklist_gui.py"
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    launcher = pythonw if pythonw.exists() else exe
    return f"{launcher} {gui_path}"


def send_toast(title: str, message: str) -> None:
    toast = Notification(
        app_id=APP_ID,
        title=title,
        msg=message,
        duration="long",
        launch=gui_launch_command(),
    )
    toast.set_audio(audio.Default, loop=False)
    toast.show()


def parse_time(value: str) -> tuple[int, int]:
    try:
        hour_str, minute_str = value.strip().split(":")
        hour, minute = int(hour_str), int(minute_str)
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return hour, minute
    except Exception:
        pass
    return 8, 0


def build_pending_message(conn) -> tuple[str, int, int]:
    rows = get_today(conn)
    total = len(rows)
    pending = [r["name"] for r in rows if not r["done"]]
    done = total - len(pending)

    lines = [f"• {name}" for name in pending[:5]]
    if len(pending) > 5:
        lines.append(f"…and {len(pending) - 5} more")

    summary = f"{len(pending)} remaining · {done}/{total} done"
    body = "\n".join(lines) + f"\n\n{summary}"
    return body, len(pending), total


def check_and_notify(conn, now: datetime | None = None) -> bool:
    """Send a reminder if it's due today and not yet sent. Returns True if sent."""
    now = now or datetime.now()
    today = today_key()

    ensure_today_rows(conn)

    reminder_time = get_setting(conn, "reminder_time", DEFAULT_REMINDER_TIME)
    hour, minute = parse_time(reminder_time)
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)

    if now < target:
        return False

    if get_setting(conn, "last_reminder_day") == today:
        return False

    body, pending_count, total = build_pending_message(conn)

    if total == 0:
        return False

    if pending_count == 0:
        # Everything already done before reminder time — no need to nag.
        set_setting(conn, "last_reminder_day", today)
        return False

    send_toast("Daily Checklist", body)
    set_setting(conn, "last_reminder_day", today)
    print(f"[{now.strftime('%H:%M:%S')}] Reminder sent ({pending_count}/{total} pending)")
    return True


def run_scheduler() -> None:
    conn = connect()
    init_db(conn)
    ensure_today_rows(conn)

    reminder_time = get_setting(conn, "reminder_time", DEFAULT_REMINDER_TIME)
    print(f"Daily checklist notifier running. Reminder time: {reminder_time}")
    print("Press Ctrl+C to stop.\n")

    while True:
        try:
            check_and_notify(conn)
        except Exception as exc:
            print("Scheduler error:", exc)
        time.sleep(CHECK_INTERVAL_SECONDS)


def main() -> None:
    parser = argparse.ArgumentParser(description="Daily checklist notifier")
    parser.add_argument(
        "--test",
        action="store_true",
        help="Send a test toast immediately and exit",
    )
    parser.add_argument(
        "--set-time",
        metavar="HH:MM",
        help="Set daily reminder time and exit",
    )
    args = parser.parse_args()

    conn = connect()
    init_db(conn)
    ensure_today_rows(conn)

    if args.set_time:
        hour, minute = parse_time(args.set_time)
        value = f"{hour:02d}:{minute:02d}"
        set_setting(conn, "reminder_time", value)
        print(f"Reminder time set to {value}")
        return

    if args.test:
        body, pending_count, total = build_pending_message(conn)
        if total == 0:
            send_toast("Daily Checklist", "No tasks yet — add some in the GUI.")
        elif pending_count == 0:
            send_toast("Daily Checklist", f"🎉 All done today ({total}/{total})!")
        else:
            send_toast("Daily Checklist", body)
        print("Test toast sent.")
        return

    try:
        run_scheduler()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()