"""Global hotkey registration."""

import keyboard


def register_hotkey(key: str, callback):
    """Register a global hotkey that fires callback on press."""
    keyboard.on_press_key(key, lambda _: callback())


def unregister_all():
    """Remove all hotkey hooks."""
    keyboard.unhook_all()
