#!/usr/bin/env python3
"""Merge metadata/*.json into data.js and create thumbnails for index.html.

Usage:  python3 build.py
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
META = ROOT / "metadata"
THUMBS = ROOT / "thumbs"
PARTIES = {"SPD", "Grüne", "Linke", "Volt", "Die PARTEI"}
THEMES = ["klima", "miete", "demokratie", "soziales", "sonstiges"]
LEVELS = {"Landtag", "Bundestag", "Kommunal", "Europa", "Sonstige"}
THUMB_EDGE = 480


def image_size(path):
    out = subprocess.run(
        ["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)],
        capture_output=True, text=True,
    ).stdout
    w = re.search(r"pixelWidth: (\d+)", out)
    h = re.search(r"pixelHeight: (\d+)", out)
    return (int(w.group(1)), int(h.group(1))) if w and h else None


def norm(text):
    return re.sub(r"[^a-z0-9äöüß]+", " ", (text or "").lower()).strip()


def source_label(name):
    """One filter label per holding institution, however the collectors spelled it."""
    low = (name or "").lower()
    if "historisches museum" in low:
        return "Deutsches Historisches Museum (über DDB)"
    if "wikimedia" in low:
        return "Wikimedia Commons"
    if "landesarchiv baden" in low:
        return "Landesarchiv Baden-Württemberg (über Europeana)"
    if "stormarn" in low:
        return "Kreisarchiv Stormarn (über DDB)"
    if "friedrich-ebert" in low:
        return "Archiv der sozialen Demokratie, FES (über Google Arts & Culture)"
    return re.split(r" \(| – ", name)[0].strip() if name else "unbekannt"


def instagram_stats(ig):
    """Instagram figures plus two ratios that put the likes into context of the channel."""
    if not isinstance(ig, dict):
        return None

    def num(key):
        v = ig.get(key)
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None

    likes, followers, median = num("likes"), num("followers"), num("account_median_likes")
    return {
        "account": ig.get("account"),
        "followers": followers,
        "median": median,
        "likes": likes,
        "rounded": bool(ig.get("likes_rounded")),
        "comments": num("comments"),
        "date": ig.get("post_date"),
        "slides": num("carousel_slides"),
        # likes per follower, and likes relative to what this channel usually gets
        "rate": round(likes / followers, 4) if likes is not None and followers else None,
        "perf": round(likes / median, 2) if likes is not None and median else None,
    }


def main():
    THUMBS.mkdir(exist_ok=True)
    posters, problems, seen_ids, seen_keys = [], [], set(), {}
    seen_urls = {}
    # Street photos from Commons go last, so a clean official file wins a duplicate.
    for meta_file in sorted(META.glob("*.json"), key=lambda f: (f.stem == "commons", f.stem)):
        try:
            records = json.loads(meta_file.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{meta_file.name}: not valid JSON ({exc})")
            continue
        for rec in records:
            rid = rec.get("id")
            rel = rec.get("file") or ""
            path = (ROOT / rel).resolve()
            if not rid or rid in seen_ids:
                problems.append(f"{meta_file.name}: missing/duplicate id {rid!r}")
                continue
            if ROOT not in path.parents or not path.is_file():
                problems.append(f"{rid}: file missing ({rel})")
                continue
            size = image_size(path)
            if not size:
                problems.append(f"{rid}: not a readable image ({rel})")
                continue
            if rec.get("party") not in PARTIES:
                problems.append(f"{rid}: unexpected party {rec.get('party')!r}")
                continue
            if not str(rec.get("source_page_url") or "").startswith("http"):
                problems.append(f"{rid}: no source_page_url")
                continue
            themes = [t for t in (rec.get("themes") or []) if t in THEMES] or ["sonstiges"]
            level = rec.get("election_level") if rec.get("election_level") in LEVELS else "Sonstige"
            year = rec.get("year") if isinstance(rec.get("year"), int) else None

            # Same catalogue item collected by two agents: keep the first. Only item-level
            # pages count; gallery pages and street photos legitimately hold several posters.
            page = (rec.get("source_page_url") or "").strip().rstrip("/")
            item_page = page if ("/item/" in page or "/wiki/File:" in page) else ""
            img_key = ((rec.get("image_url") or "").strip(), norm(rec.get("slogan")))
            dup = seen_urls.get(item_page) if item_page else None
            dup = dup or (seen_urls.get(img_key) if img_key[0] else None)
            if dup:
                problems.append(f"{rid}: same source item as {dup} (skipped)")
                continue
            if item_page:
                seen_urls[item_page] = rid
            if img_key[0]:
                seen_urls[img_key] = rid

            # Same party + year + slogan from two sources: keep the first, note the other.
            # Instagram posts are never merged by slogan: the same motif on two channels is
            # exactly the comparison the performance figures are for.
            key = (rec["party"], year, "" if rec.get("instagram") else norm(rec.get("slogan")))
            if key[2] and key in seen_keys:
                seen_keys[key].setdefault("also_at", []).append(rec.get("source_page_url"))
                problems.append(f"{rid}: duplicate of {seen_keys[key]['id']} (skipped)")
                continue

            thumb = THUMBS / f"{rid}.jpg"
            if not thumb.exists() or thumb.stat().st_mtime < path.stat().st_mtime:
                subprocess.run(
                    ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "70",
                     "-Z", str(THUMB_EDGE), str(path), "--out", str(thumb)],
                    capture_output=True,
                )
            out = {
                "id": rid,
                "file": rel,
                "thumb": f"thumbs/{rid}.jpg" if thumb.exists() else rel,
                "w": size[0], "h": size[1],
                "party": rec["party"],
                "party_detail": rec.get("party_detail"),
                "year": year,
                "year_uncertain": bool(rec.get("year_uncertain")),
                "level": level,
                "election": rec.get("election"),
                "region": rec.get("region"),
                "themes": themes,
                "slogan": rec.get("slogan"),
                "description": rec.get("description"),
                "creator": rec.get("creator"),
                "source_name": source_label(rec.get("source_name")),
                "source_page_url": rec.get("source_page_url"),
                "image_url": rec.get("image_url"),
                "rights": rec.get("rights"),
                "collection": meta_file.stem,
                "ig": instagram_stats(rec.get("instagram")),
            }
            seen_ids.add(rid)
            if key[2]:
                seen_keys[key] = out
            posters.append(out)

    posters.sort(key=lambda p: (p["year"] or 0, p["party"], p["id"]))
    payload = json.dumps(posters, ensure_ascii=False, indent=1).replace("</", "<\\/")
    (ROOT / "data.js").write_text(f"window.POSTERS = {payload};\n", encoding="utf-8")

    print(f"{len(posters)} posters written to data.js")
    for field in ("party", "level", "collection"):
        counts = {}
        for p in posters:
            counts[p[field]] = counts.get(p[field], 0) + 1
        print(f"  {field}: {dict(sorted(counts.items(), key=lambda kv: -kv[1]))}")
    tcounts = {t: sum(t in p["themes"] for p in posters) for t in THEMES}
    print(f"  themes: {tcounts}")
    if problems:
        print(f"\n{len(problems)} skipped/problem records:", file=sys.stderr)
        for line in problems:
            print("  " + line, file=sys.stderr)


if __name__ == "__main__":
    main()
