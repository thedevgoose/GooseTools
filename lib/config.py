"""
Loads user-editable defaults from config.yaml at the project root.
Falls back to sane defaults if the file or keys are missing, so the
tool never hard-crashes just because config.yaml wasn't customized yet.
"""

from pathlib import Path
import yaml

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.yaml"

DEFAULTS = {
    "git": {
        "name": "",
        "email": "",
    },
    "wordlists": {
        "directory": "/usr/share/wordlists",
        "default": "/usr/share/wordlists/dirb/common.txt",
    },
    "nmap": {
        "default_args": "-sV -sC -T4",
    },
    "sync": {
        "repos": [],
    },
    "wallpaper": {
        "path": "",
    },
}


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        return DEFAULTS

    with open(CONFIG_PATH) as f:
        user_config = yaml.safe_load(f) or {}

    # Shallow-merge user config over defaults so partial config.yaml files work.
    merged = DEFAULTS.copy()
    for key, value in user_config.items():
        if isinstance(value, dict) and key in merged:
            merged[key] = {**merged[key], **value}
        else:
            merged[key] = value
    return merged


config = load_config()
