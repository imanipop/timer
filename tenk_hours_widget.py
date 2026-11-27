"""10,000 Hours mini desktop widget.

Run:  python tenk_hours_widget.py     (Windows: pythonw tenk_hours_widget.py to hide the console)

- Tiny borderless clock that stays on top, in the top-right corner by default
- Click it to start / pause (pausing saves your time)
- Drag it to move it anywhere; it remembers the spot
- Right-click (Mac: right-click or Ctrl-click) for the menu: add/subtract time,
  set goal, snap to a corner, reset, quit
- Progress is saved in ~/.tenk_hours.json
"""
import json
import os
import time
import tkinter as tk
from tkinter import messagebox, simpledialog

SAVE = os.path.join(os.path.expanduser("~"), ".tenk_hours.json")
BG, FG, MUTED, GREEN = "#161715", "#ecebe6", "#9a998f", "#5fbf8b"

state = {"goal": 10000.0, "logged": 0.0, "start": None, "x": None, "y": None, "corner": "right"}
try:
    with open(SAVE, "r", encoding="utf-8") as f:
        state.update(json.load(f))
except Exception:
    pass


def save():
    try:
        with open(SAVE, "w", encoding="utf-8") as f:
            json.dump(state, f)
    except Exception:
        pass


def fmt(sec):
    sec = max(0, int(sec))
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def session_sec():
    return time.time() - state["start"] if state["start"] else 0.0


def total_sec():
    return state["logged"] + session_sec()


root = tk.Tk()
root.title("10,000h")
root.overrideredirect(True)
root.attributes("-topmost", True)
try:
    root.attributes("-alpha", 0.88)
except Exception:
    pass
root.configure(bg=BG)

frame = tk.Frame(root, bg=BG, padx=10, pady=5)
frame.pack()
clock = tk.Label(frame, text="", font=("Consolas", 17, "bold"), fg=FG, bg=BG)
clock.pack()
info = tk.Label(frame, text="", font=("Segoe UI", 8), fg=MUTED, bg=BG)
info.pack()


def place_window(force_corner=False):
    root.update_idletasks()
    w, h = root.winfo_reqwidth(), root.winfo_reqheight()
    if not force_corner and state["x"] is not None and state["y"] is not None:
        x, y = int(state["x"]), int(state["y"])
    else:
        sw = root.winfo_screenwidth()
        x = sw - w - 12 if state["corner"] == "right" else 12
        y = 12
        state["x"], state["y"] = x, y
    root.geometry(f"+{x}+{y}")


def snap(corner):
    state["corner"] = corner
    place_window(force_corner=True)
    save()


def toggle():
    if state["start"]:
        state["logged"] += session_sec()
        state["start"] = None
    else:
        state["start"] = time.time()
    save()
    refresh()


def adjust(sign):
    v = simpledialog.askfloat(
        "Add time" if sign > 0 else "Subtract time",
        "Hours (decimals ok, e.g. 1.5):",
        parent=root, minvalue=0,
    )
    if v:
        state["logged"] = max(0.0, state["logged"] + sign * v * 3600)
        save()
        refresh()


def set_goal():
    v = simpledialog.askfloat("Goal", "Goal in hours:", parent=root,
                              initialvalue=state["goal"], minvalue=1)
    if v:
        state["goal"] = v
        save()
        refresh()


def reset():
    if messagebox.askyesno("Reset", "Reset all logged time to zero?", parent=root):
        state["logged"] = 0.0
        state["start"] = None
        save()
        refresh()


def quit_app():
    if state["start"]:  # bank the running session so closed time isn't counted
        state["logged"] += session_sec()
        state["start"] = None
    save()
    root.destroy()


menu = tk.Menu(root, tearoff=0)
menu.add_command(label="Start / Pause", command=toggle)
menu.add_separator()
menu.add_command(label="Add time...", command=lambda: adjust(1))
menu.add_command(label="Subtract time...", command=lambda: adjust(-1))
menu.add_command(label="Set goal...", command=set_goal)
menu.add_separator()
menu.add_command(label="Snap to top-right", command=lambda: snap("right"))
menu.add_command(label="Snap to top-left", command=lambda: snap("left"))
menu.add_separator()
menu.add_command(label="Reset", command=reset)
menu.add_command(label="Quit", command=quit_app)


def popup(event):
    menu.tk_popup(event.x_root, event.y_root)


drag = {"x": 0, "y": 0, "moved": False}


def press(e):
    drag["x"], drag["y"], drag["moved"] = e.x_root, e.y_root, False


def motion(e):
    dx, dy = e.x_root - drag["x"], e.y_root - drag["y"]
    if abs(dx) + abs(dy) > 4:
        drag["moved"] = True
    if drag["moved"]:
        nx, ny = root.winfo_x() + dx, root.winfo_y() + dy
        root.geometry(f"+{nx}+{ny}")
        drag["x"], drag["y"] = e.x_root, e.y_root


def release(e):
    if drag["moved"]:
        state["x"], state["y"] = root.winfo_x(), root.winfo_y()
        save()
    else:
        toggle()


for widget in (root,):  # child widgets inherit root's bindings; binding them too fires every click twice
    widget.bind("<ButtonPress-1>", press)
    widget.bind("<B1-Motion>", motion)
    widget.bind("<ButtonRelease-1>", release)
    widget.bind("<Button-3>", popup)
    widget.bind("<Button-2>", popup)
    widget.bind("<Control-Button-1>", popup)


def refresh():
    goal_sec = state["goal"] * 3600
    total = total_sec()
    running = bool(state["start"])
    clock.config(text=fmt(goal_sec - total), fg=GREEN if running else FG)
    pct = min(100.0, total / goal_sec * 100)
    icon = "\u25b6" if running else "\u23f8"
    info.config(text=f"{icon}  {total / 3600:.1f}h of {state['goal']:g}h  \u00b7  {pct:.3f}%")


tick_count = 0


def tick():
    global tick_count
    refresh()
    tick_count += 1
    if state["start"] and tick_count % 60 == 0:  # autosave every ~30s while running
        save()
    root.after(500, tick)


root.protocol("WM_DELETE_WINDOW", quit_app)
refresh()
place_window()
tick()
root.mainloop()
