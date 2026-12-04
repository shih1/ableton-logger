from pynput import keyboard
from AppKit import NSWorkspace

def is_ableton_focused():
    app = NSWorkspace.sharedWorkspace().frontmostApplication()
    name = app.localizedName() if app else ""
    return "Live" in name or "Ableton" in name

ABLETON_SHORTCUTS = {
    "Transport": {
        '<ctrl>+l': "Toggle Loop Selection",
        '<space>': "Play/Stop",
        '<f9>': "Record",
        'o': "Toggle Metronome",
    },
    "Editing": {
        '<ctrl>+d': "Duplicate",
        '<ctrl>+<shift>+d': "Duplicate Time",
        '<ctrl>+e': "Split Clip / Add-Remove Stop Button",
        '<ctrl>+j': "Consolidate",
        '<ctrl>+r': "Rename",
        '<ctrl>+i': "Insert Silence / Scene",
        '<ctrl>+u': "Quantize",
        '0': "Activate/Deactivate (Mute)",
    },
    "View Toggles": {
        '<tab>': "Toggle Session/Arrangement",
        '<shift>+<tab>': "Toggle Clip/Device View",
        '<ctrl>+<alt>+b': "Show/Hide Browser",
        '<ctrl>+<alt>+m': "Show/Hide Mixer",
        '<ctrl>+<alt>+i': "Show/Hide I/O",
        '<ctrl>+<alt>+l': "Show/Hide Detail View",
    },
    "Creation": {
        '<ctrl>+t': "Insert Audio Track",
        '<ctrl>+<shift>+t': "Insert MIDI Track",
        '<ctrl>+<alt>+t': "Insert Return Track",
        '<ctrl>+g': "Group Selected",
        '<ctrl>+<shift>+g': "Ungroup Selected",
    }
}

def log_event(category, action, key_combo):
    print(f"[KEYBOARD] [{category:^12}] {action:<35} | Key: {key_combo}")

hotkey_map = {}
for category, shortcuts in ABLETON_SHORTCUTS.items():
    for combo, action in shortcuts.items():
        def make_callback(cat=category, act=action, comb=combo):
            return lambda: log_event(cat, act, comb) if is_ableton_focused() else None
        hotkey_map[combo] = make_callback()

def start():
    print("[KEYBOARD] Shortcut logger active...")
    with keyboard.GlobalHotKeys(hotkey_map) as h:
        h.join()

if __name__ == "__main__":
    try:
        start()
    except KeyboardInterrupt:
        print("\nKeyboard logger stopped.")
