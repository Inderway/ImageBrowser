import os
from datetime import datetime

import database

FILTER_OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "filter_output")


def filter_images(tag_names, batch_size, extension_length):
    database.cleanup_missing_images()
    image_ids = database.get_unvisited_by_tags(tag_names, batch_size, extension_length)
    if not image_ids:
        return None, 0

    conn = database.get_conn()
    c = conn.cursor()
    placeholders = ",".join("?" * len(image_ids))
    c.execute(
        f"SELECT abs_path FROM images WHERE id IN ({placeholders}) ORDER BY rel_path, d1, d2",
        list(image_ids),
    )
    paths = [os.path.normpath(r["abs_path"]) for r in c.fetchall()]
    conn.close()

    now = datetime.now()
    list_filename = f"imglist-{now.strftime('%Y%m%d-%H-%M')}.txt"
    list_filepath = os.path.join(FILTER_OUTPUT, list_filename)
    os.makedirs(FILTER_OUTPUT, exist_ok=True)
    with open(list_filepath, "w", encoding="utf-8-sig") as f:
        for p in paths:
            f.write(p + "\n")

    database.mark_visited(image_ids)
    return list_filepath, len(paths)


def get_filter_results():
    results = []
    if not os.path.isdir(FILTER_OUTPUT):
        return results
    for fn in sorted(os.listdir(FILTER_OUTPUT), reverse=True):
        if fn.startswith("imglist-") and fn.endswith(".txt"):
            fp = os.path.join(FILTER_OUTPUT, fn)
            with open(fp, "r", encoding="utf-8-sig") as f:
                count = sum(1 for _ in f)
            results.append((fn, fp, count))
    return results
