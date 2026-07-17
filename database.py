import os
import sqlite3

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "image_browser.db")


def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            rel_path TEXT NOT NULL,
            abs_path TEXT NOT NULL UNIQUE,
            d1 TEXT,
            d2 INTEGER,
            visited INTEGER DEFAULT 0
        )
        """
    )
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            depth INTEGER DEFAULT 1
        )
        """
    )
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS image_tags (
            image_id INTEGER NOT NULL,
            tag_id INTEGER NOT NULL,
            tag_depth INTEGER DEFAULT 1,
            PRIMARY KEY (image_id, tag_id),
            FOREIGN KEY (image_id) REFERENCES images(id),
            FOREIGN KEY (tag_id) REFERENCES tags(id)
        )
        """
    )
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS browse_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            list_file TEXT NOT NULL,
            browse_time TEXT NOT NULL,
            image_count INTEGER DEFAULT 0
        )
        """
    )
    c.execute("CREATE INDEX IF NOT EXISTS idx_images_rel_path ON images(rel_path)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_images_visited ON images(visited)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_image_tags_image ON image_tags(image_id)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_image_tags_tag ON image_tags(tag_id)")
    _migrate_d1_to_text(conn)
    conn.commit()
    conn.close()


def _migrate_d1_to_text(conn):
    c = conn.cursor()
    try:
        c.execute("SELECT typeof(d1) FROM images LIMIT 1")
        row = c.fetchone()
        if row and row[0] == "integer":
            c.execute("ALTER TABLE images RENAME COLUMN d1 TO d1_old")
            c.execute("ALTER TABLE images ADD COLUMN d1 TEXT")
            c.execute("UPDATE images SET d1 = CAST(d1_old AS TEXT)")
            try:
                c.execute("ALTER TABLE images DROP COLUMN d1_old")
            except Exception:
                pass
    except Exception:
        pass


def clear_images():
    conn = get_conn()
    c = conn.cursor()
    c.execute("DELETE FROM image_tags")
    c.execute("DELETE FROM images")
    c.execute("DELETE FROM tags")
    c.execute("DELETE FROM browse_log")
    conn.commit()
    conn.close()


def upsert_image(abs_path, rel_path, filename, d1, d2, tag_names, tag_depths):
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "INSERT OR IGNORE INTO images (filename, rel_path, abs_path, d1, d2) VALUES (?,?,?,?,?)",
        (filename, rel_path, abs_path, d1, d2),
    )
    if c.rowcount == 0:
        conn.close()
        return
    image_id = c.lastrowid
    for name, depth in zip(tag_names, tag_depths):
        c.execute("INSERT OR IGNORE INTO tags (name, depth) VALUES (?,?)", (name, depth))
        c.execute("SELECT id FROM tags WHERE name=?", (name,))
        tag_row = c.fetchone()
        if tag_row:
            c.execute(
                "INSERT OR IGNORE INTO image_tags (image_id, tag_id, tag_depth) VALUES (?,?,?)",
                (image_id, tag_row["id"], depth),
            )
    conn.commit()
    conn.close()


def get_unvisited_by_tags(tag_names, batch_size, extension_length):
    conn = get_conn()
    c = conn.cursor()
    if not tag_names:
        placeholders = ""
        params = []
    else:
        tag_filter = " AND ".join(
            f"i.id IN (SELECT it.image_id FROM image_tags it JOIN tags t ON it.tag_id=t.id WHERE t.name=?)"
            for _ in tag_names
        )
        placeholders = f"AND {tag_filter}"
        params = list(tag_names)

    c.execute(
        f"""
        SELECT i.id, i.abs_path, i.rel_path, i.d1, i.d2, i.filename
        FROM images i
        WHERE i.visited=0 {placeholders}
        GROUP BY i.d1, i.rel_path
        ORDER BY i.rel_path, i.d1, i.d2
        LIMIT ?
        """,
        params + [batch_size],
    )
    seeds = c.fetchall()

    result_ids = []
    for seed in seeds:
        d1_val = seed["d1"]
        rel = seed["rel_path"]
        c.execute(
            """
            SELECT id, d2 FROM images
            WHERE visited=0 AND d1=? AND rel_path=?
            ORDER BY d2
            """,
            (d1_val, rel),
        )
        series = c.fetchall()
        visited = set()
        for img in series:
            if img["id"] in visited:
                continue
            group = _expand_series(img["id"], img["d2"], series, extension_length)
            visited.update(g["id"] for g in group)
            if any(g["id"] == seed["id"] for g in group):
                result_ids.extend(g["id"] for g in group)
                break

    conn.close()
    return list(set(result_ids))


def _expand_series(seed_id, seed_d2, all_series, extension_length):
    result = []
    d2_set = {row["d2"]: row for row in all_series}
    sorted_d2 = sorted(d2_set.keys())
    idx = sorted_d2.index(seed_d2)
    result.append(d2_set[seed_d2])
    i = idx - 1
    while i >= 0:
        if sorted_d2[i + 1] - sorted_d2[i] <= extension_length:
            result.append(d2_set[sorted_d2[i]])
            i -= 1
        else:
            break
    i = idx + 1
    while i < len(sorted_d2):
        if sorted_d2[i] - sorted_d2[i - 1] <= extension_length:
            result.append(d2_set[sorted_d2[i]])
            i += 1
        else:
            break
    return result


def reset_visited():
    conn = get_conn()
    c = conn.cursor()
    c.execute("UPDATE images SET visited=0")
    conn.commit()
    conn.close()


def cleanup_missing_images():
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT id, abs_path FROM images")
    rows = c.fetchall()
    missing_ids = [r["id"] for r in rows if not os.path.isfile(r["abs_path"])]
    if missing_ids:
        placeholders = ",".join("?" * len(missing_ids))
        c.execute(f"DELETE FROM image_tags WHERE image_id IN ({placeholders})", missing_ids)
        c.execute(f"DELETE FROM images WHERE id IN ({placeholders})", missing_ids)
    c.execute(
        "DELETE FROM tags WHERE id NOT IN (SELECT DISTINCT tag_id FROM image_tags)"
    )
    cleaned = len(missing_ids)
    conn.commit()
    conn.close()
    return cleaned


def mark_visited(image_ids):
    if not image_ids:
        return
    conn = get_conn()
    c = conn.cursor()
    placeholders = ",".join("?" * len(image_ids))
    c.execute(
        f"UPDATE images SET visited=1 WHERE id IN ({placeholders})", list(image_ids)
    )
    conn.commit()
    conn.close()


def log_browse(list_file, image_count):
    conn = get_conn()
    c = conn.cursor()
    from datetime import datetime

    c.execute(
        "INSERT INTO browse_log (list_file, browse_time, image_count) VALUES (?,?,?)",
        (list_file, datetime.now().isoformat(), image_count),
    )
    conn.commit()
    conn.close()


def get_all_tags():
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT name, depth FROM tags ORDER BY depth, name")
    rows = c.fetchall()
    conn.close()
    return [(r["name"], r["depth"]) for r in rows]


def get_stats():
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) as cnt FROM images")
    total = c.fetchone()["cnt"]
    c.execute("SELECT COUNT(*) as cnt FROM images WHERE visited=1")
    filtered = c.fetchone()["cnt"]
    c.execute("SELECT COUNT(*) as cnt FROM browse_log")
    browsed_count = c.fetchone()["cnt"]
    c.execute("SELECT SUM(image_count) as cnt FROM browse_log")
    browsed_images = c.fetchone()["cnt"] or 0
    c.execute("SELECT COUNT(*) as cnt FROM tags")
    tag_count = c.fetchone()["cnt"]
    conn.close()
    return {
        "total_images": total,
        "filtered_images": filtered,
        "browse_sessions": browsed_count,
        "browsed_images": browsed_images,
        "tag_count": tag_count,
    }


def compute_tag_depths():
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT id, name FROM tags")
    tags = c.fetchall()
    for tag in tags:
        c.execute(
            "SELECT DISTINCT tag_depth FROM image_tags WHERE tag_id=?",
            (tag["id"],),
        )
        depths = {r["tag_depth"] for r in c.fetchall()}
        if 1 in depths:
            final_depth = 1
        elif len(depths) > 1:
            final_depth = 3
        else:
            final_depth = min(depths) if depths else 1
        c.execute("UPDATE tags SET depth=? WHERE name=?", (final_depth, tag["name"]))
    conn.commit()
    conn.close()
