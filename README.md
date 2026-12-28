<div align="center">

# 🎯 Daily Checklist

### *Offline-first habit & achievement tracker for Windows*

**No accounts. No cloud. No subscriptions.**  
Just a fast desktop app, local SQLite history, streak tracking, and native Windows reminders that work even when your laptop was asleep.

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)]()
[![Offline](https://img.shields.io/badge/Offline-100%25-16a34a?style=for-the-badge&logo=sqlite&logoColor=white)]()
[![GUI](https://img.shields.io/badge/GUI-Tkinter-2563eb?style=for-the-badge)]()

</div>

---

## ✨ Why this exists

Most habit trackers want an account, a subscription, and your data in someone else’s cloud.  
**Daily Checklist** is the opposite:

- ⚡ **Instant** — opens locally, updates instantly
- 🔒 **Private** — everything lives in a single local `checklist.db` file
- 🌙 **Offline** — zero internet required
- 🔔 **Reliable reminders** — native Windows toasts at your chosen time
- 🧠 **Smart catch-up** — if your laptop was off at reminder time, you get nudged when you log back in
- 🔥 **Streaks** — automatically tracks consecutive days per task

---

## 📸 Preview

![Daily Checklist GUI](screenshots/Preview.png)

| Feature | What you get |
|---|---|
| 🎨 **Light & Dark themes** | Toggle with one click or `Ctrl+D` — remembered automatically |
| 📊 **Animated progress bar** | Live completion percentage + green celebration state |
| 🔥 **Streak badges** | Consecutive-day count next to every task |
| ✨ **Hover cards** | Smooth row hover + red delete indicator |
| ↩️ **Undo delete** | 6-second snackbar so you never lose a task by accident |
| ⏰ **In-app reminder editor** | Click `⏰ HH:MM` in the footer to change schedule |
| 🖥️ **CLI + GUI** | Both share the same database |
| 🚀 **Silent autostart** | Runs in the background from Windows login |

---

## 🧠 How it works

```text
        ┌────────────────────┐
        │  checklist_gui.py  │  ← Modern Tkinter desktop app
        └─────────┬──────────┘
                  │
        ┌─────────▼──────────┐        ┌────────────────────┐
        │       db.py        │◄──────►│  checklist.db      │
        │  shared SQLite     │        │  local private data│
        └─────────▲──────────┘        └────────────────────┘
                  │
        ┌─────────┴──────────┐        ┌────────────────────┐
        │  checklist_cli.py  │        │    notifier.py     │
        │  quick terminal UI │        │ scheduler + toasts │
        └────────────────────┘        └─────────┬──────────┘
                                                │
                                      Windows Toast 🔔
                                      (catches missed days
                                       when laptop wakes)
```

Everything runs locally on your machine. The background notifier polls every 30 seconds, checks whether today’s reminder is due and not yet fired, and sends a **native Windows toast** listing only your pending tasks.

---

## 🚀 Quick Start

### 🖱️ Easiest way (no terminal)
> Requires Python 3.10+ installed first from [python.org](https://www.python.org/downloads/) (tick **“Add python.exe to PATH”**).

1. Double-click **`Start.bat`** to launch the app.
2. Double-click **`Setup_Reminders.bat`** once to enable automatic background reminders at Windows login.

### 1. Clone & install

```powershell
git clone https://github.com/Oswald179/Daily_Checklist.git
cd Daily_Checklist
py -m pip install -r requirements.txt
```

### 2. Launch the GUI

```powershell
py checklist_gui.py
```

### 3. (Optional) Launch the CLI

```powershell
py checklist_cli.py
```

> 💡 Both interfaces share `checklist.db`, so ticking a task in one shows up in the other.

---

## ⏰ Set & Forget: Background Reminders

The app stays quiet until your reminder time, then pops a native Windows notification.

### Test it right now

```powershell
py notifier.py --test
```

### Change reminder time

**From the GUI (easiest):** click the **`⏰ HH:MM`** button in the bottom-left footer.

**From the terminal:**

```powershell
py notifier.py --set-time 08:30
```

### Run silently at Windows login

1. Double-click **`start_notifier.vbs`** once to verify it starts with no console window.
2. Press **`Win + R`**, type `shell:startup`, press Enter.
3. Put a shortcut to `start_notifier.vbs` in that folder.

Done. Every login, the scheduler starts hidden in the background and handles reminders automatically.

---

## ⌨️ Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl + N` | Focus the add-task box |
| `Ctrl + D` | Toggle Light / Dark theme |
| `F5` | Refresh today’s list |
| `Enter` | Add task (when typing) |
| `Esc` | Clear the task input |

---

## 💻 CLI Commands

When running `py checklist_cli.py`:

| Command | Action |
|---|---|
| `s` | Show today’s checklist |
| `a` | Add a new task |
| `t N` | Tick task #N |
| `u N` | Untick task #N |
| `q` | Quit |

---

## 📁 Project Structure

```text
Daily_Checklist/
├── db.py                  # Shared SQLite layer (tasks, results, streaks, settings)
├── checklist_gui.py       # Modern Tkinter desktop GUI
├── checklist_cli.py       # Lightweight terminal interface
├── notifier.py            # Scheduler + Windows toast notifications + catch-up logic
├── start_notifier.vbs     # Silent background launcher for Windows login
├── Start.bat              # One-click app launcher (auto-installs requirements)
├── Setup_Reminders.bat    # One-click background reminder setup
├── screenshots/           # Preview images for README
│   └── Preview.png
├── requirements.txt       # Third-party dependencies (winotify)
├── README.md
├── .gitignore             # Keeps your personal checklist.db out of Git
└── checklist.db           # Your local data (created automatically, never committed)
```

---

## 🛡️ Privacy

- **No accounts**
- **No telemetry**
- **No network calls**
- **No cloud sync**

Your tasks, completion history, and streaks never leave your computer.

---

## 🛠️ Built With

- **Python 3** — core language
- **Tkinter** — zero-dependency desktop GUI
- **SQLite** — embedded local storage
- **winotify** — native Windows toast notifications

---

## 👤 Author

<div align="center">

### **Nyamedor Oswald A.**

*Software Developer · Python & Automation Enthusiast*

[![GitHub](https://img.shields.io/badge/GitHub-Oswald179-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Oswald179)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Nyamedor%20Oswald%20A.-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/oswald-nyamedor-297441256)
[![Repo](https://img.shields.io/badge/Repo-Daily__Checklist-2563eb?style=for-the-badge&logo=git&logoColor=white)](https://github.com/Oswald179/Daily_Checklist)

</div>

### 🤝 Connect & Contribute

- 💡 Have an idea or found a bug? Open an [Issue](https://github.com/Oswald179/Daily_Checklist/issues).
- 🛠️ Want to improve it? Pull requests are welcome — fork the repo and submit a PR.
- ⭐ If this project helps your daily routine, consider giving it a **star** on GitHub!

---

<div align="center">

**Built with ❤️ by Nyamedor Oswald A.**  
*Made for people who just want to get things done — consistently.*

</div>