"""Configuration management — loads config.yaml and system prompt."""

import os
import yaml

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CONFIG_PATH = os.path.join(_BASE_DIR, "config.yaml")
_PROMPT_PATH = os.path.join(_BASE_DIR, "prompts", "system_prompt.txt")

_DEFAULT = {
    "hotkey": "f8",
    "model": "claude-haiku-4-5-20251001",
    "window_title": "poker",
    "overlay": {
        "width": 340,
        "height": 220,
        "x": 50,
        "y": 50,
        "alpha": 0.85,
        "auto_hide_seconds": 15,
    },
    "inference": {
        "temperature": 0.3,
        "num_predict": 300,
    },
}


def load_config() -> dict:
    """Load config from YAML, falling back to defaults."""
    cfg = dict(_DEFAULT)
    if os.path.exists(_CONFIG_PATH):
        with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
            user_cfg = yaml.safe_load(f) or {}
        # Shallow merge top-level keys, deep merge nested dicts
        for key, val in user_cfg.items():
            if isinstance(val, dict) and isinstance(cfg.get(key), dict):
                cfg[key] = {**cfg[key], **val}
            else:
                cfg[key] = val
    return cfg


def load_system_prompt() -> str:
    """Load the system prompt from the prompts directory."""
    if os.path.exists(_PROMPT_PATH):
        with open(_PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read().strip()
    raise FileNotFoundError(f"System prompt not found at {_PROMPT_PATH}")
