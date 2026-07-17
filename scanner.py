import os
import re
import shutil

import database

IMG_PATTERN = re.compile(
    r"^(\d+(?:_\d+)*)\s?\(j?(\d+)\)\.(png|gif|jpg|jpeg|bmp|webp)$", re.IGNORECASE
)
IMG_EXTS = {".png", ".gif", ".jpg", ".jpeg", ".bmp", ".webp"}


def scan_library(parent_path):
    database.clear_images()
    for dirpath, dirnames, filenames in os.walk(parent_path):
        rel_dir = os.path.relpath(dirpath, parent_path)
        tag_names, tag_depths = _extract_tags(rel_dir)
        for fn in filenames:
            m = IMG_PATTERN.match(fn)
            if not m:
                continue
            d1 = m.group(1)
            d2 = int(m.group(2))
            abs_path = os.path.normpath(os.path.join(dirpath, fn))
            rel_path = rel_dir
            database.upsert_image(abs_path, rel_path, fn, d1, d2, tag_names, tag_depths)
    database.compute_tag_depths()


def _extract_tags(rel_dir):
    if rel_dir == ".":
        return [], []
    parts = rel_dir.replace("\\", "/").split("/")
    tags = []
    depths = []
    for i, part in enumerate(parts):
        if part:
            tags.append(part)
            depths.append(i + 1)
    return tags, depths


def sync_buffer(parent_path, buffer_path):
    if not buffer_path or not os.path.isdir(buffer_path):
        return
    for dirpath, dirnames, filenames in os.walk(buffer_path):
        rel_dir = os.path.relpath(dirpath, buffer_path)
        dst_dir = os.path.join(parent_path, rel_dir)
        os.makedirs(dst_dir, exist_ok=True)
        for fn in filenames:
            if not IMG_PATTERN.match(fn):
                continue
            src = os.path.normpath(os.path.join(dirpath, fn))
            dst = os.path.normpath(os.path.join(dst_dir, fn))
            if os.path.exists(dst):
                base, ext = os.path.splitext(fn)
                idx = 1
                while os.path.exists(dst):
                    dst = os.path.join(dst_dir, f"{base}_{idx}{ext}")
                    idx += 1
            shutil.move(src, dst)


def sync_buffer_structure(parent_path, buffer_path):
    if not buffer_path:
        return
    os.makedirs(buffer_path, exist_ok=True)
    lib_dirs = set()
    for dirpath, dirnames, filenames in os.walk(parent_path):
        rel_dir = os.path.relpath(dirpath, parent_path)
        if rel_dir == ".":
            continue
        lib_dirs.add(rel_dir.replace("\\", "/"))
        target = os.path.join(buffer_path, rel_dir)
        os.makedirs(target, exist_ok=True)
    for dirpath, dirnames, filenames in os.walk(buffer_path, topdown=False):
        rel_dir = os.path.relpath(dirpath, buffer_path)
        if rel_dir == ".":
            continue
        norm = rel_dir.replace("\\", "/")
        if norm not in lib_dirs:
            try:
                if not os.listdir(dirpath):
                    os.rmdir(dirpath)
            except OSError:
                pass
