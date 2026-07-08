import json
import os

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

DEFAULT_CONFIG = {
    "parent_path": "",
    "batch_size": 200,
    "extension_length": 2,
    "img_buffer_path": "",
    "xnview_path": "",
}


def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        for k, v in DEFAULT_CONFIG.items():
            cfg.setdefault(k, v)
        return cfg
    return dict(DEFAULT_CONFIG)


def save_config(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def validate_paths(cfg):
    issues = []
    if not cfg.get("parent_path") or not os.path.isdir(cfg["parent_path"]):
        issues.append("parent_path")
    if not cfg.get("img_buffer_path") or not os.path.isdir(cfg["img_buffer_path"]):
        issues.append("img_buffer_path")
    if not cfg.get("xnview_path") or not os.path.isfile(
        os.path.join(cfg["xnview_path"], "xnviewmp.exe")
    ):
        issues.append("xnview_path")
    return issues
