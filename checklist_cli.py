#!/usr/bin/env python3
"""Daily checklist — terminal interface."""

from db import (
    add_task,
    connect,
    ensure_today_rows,
    get_today,
    init_db,
    set_done_by_index,
    today_key,
)


def show_today(conn) -> None:
    rows = get_today(conn)
    if not rows:
        print("  No tasks yet. Add one with 'a'.")
        return
    done_count = sum(1 for r in rows if r["done"])
    print(f"\n  {today_key()}  —  {done_count}/{len(rows)} done")
    print("  " + "-" * 38)
    for i, r in enumerate(rows, start=1):
        mark = "x" if r["done"] else " "
        print(f"  [{mark}] {i}. {r['name']}")
    print()


def main() -> None:
    conn = connect()
    init_db(conn)
    ensure_today_rows(conn)

    print("Daily checklist (CLI).")
    print("Commands: s=show  a=add  t N=tick  u N=untick  q=quit")

    while True:
        try:
            cmd = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if cmd in ("q", "quit", "exit"):
            break
        elif cmd == "s":
            show_today(conn)
        elif cmd == "a":
            name = input("  Task name: ").strip()
            if add_task(conn, name):
                print(f"  Added '{name}'.")
            else:
                print("  (empty or already exists)")
            ensure_today_rows(conn)
        elif cmd.startswith("t "):
            try:
                if set_done_by_index(conn, int(cmd[2:]), 1):
                    print("  Ticked.")
                else:
                    print("  Invalid task number.")
            except ValueError:
                print("  Usage: t <number>")
        elif cmd.startswith("u "):
            try:
                if set_done_by_index(conn, int(cmd[2:]), 0):
                    print("  Unticked.")
                else:
                    print("  Invalid task number.")
            except ValueError:
                print("  Usage: u <number>")
        elif cmd == "":
            continue
        else:
            print("  Unknown command. Try: s, a, t N, u N, q")


if __name__ == "__main__":
    main()