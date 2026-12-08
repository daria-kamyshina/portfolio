#!/usr/bin/env python3
"""Syncs published cycles & works from Notion ('Torf — Портфолио 2.0') into data/portfolio.json.

Strict safety rules:
1. Only rows with checkbox 'На сайт' == True are synced.
2. Inside each work page, ONLY blocks ABOVE '🔒 Студия' (or the first horizontal divider '---') are read.
   Everything in '🔒 Студия / Процесс / Черновики' is completely ignored.
3. Images uploaded in '🌐 Фото для сайта' are downloaded locally into media/notion/ so Notion's
   expiring S3 URLs never break on GitHub Pages.

Requires environment variable:
  NOTION_TOKEN  — Internal Integration Secret connected to 'Torf — Портфолио 2.0'
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "portfolio.json"
NOTION_MEDIA = ROOT / "media" / "notion"

CYCLES_DB_ID = os.environ.get("NOTION_CYCLES_DB_ID", "42e34517-77d6-8136-aec0-eb5059baa8f4")
WORKS_DB_ID = os.environ.get("NOTION_WORKS_DB_ID", "42e34517-77d6-8155-bd09-f25a34ef7599")
CYCLES_DS_ID = os.environ.get("NOTION_CYCLES_DS_ID", "42e34517-77d6-8135-9b7a-000b88ec8875")
WORKS_DS_ID = os.environ.get("NOTION_WORKS_DS_ID", "42e34517-77d6-819b-ac23-000bf87de7b3")
NOTION_VERSION = "2022-06-28"


def notion_req(path: str, token: str, method: str = "GET", body: dict | None = None, version: str = NOTION_VERSION) -> dict:
    url = f"https://api.notion.com/v1/{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Notion-Version": version,
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        print(f"Notion API error {e.code} on {method} {url}: {err_body}")
        raise


def query_db(db_id: str, ds_id: str, token: str, body: dict) -> dict:
    try:
        return notion_req(f"databases/{db_id}/query", token, method="POST", body=body, version="2022-06-28")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return notion_req(f"data_sources/{ds_id}/query", token, method="POST", body=body, version="2025-09-03")
        raise


def rich_text_plain(items: list[dict]) -> str:
    return "".join(x.get("plain_text", "") for x in items or []).strip()


def get_blocks(block_id: str, token: str) -> list[dict]:
    blocks: list[dict] = []
    cursor = None
    while True:
        qs = f"?page_size=100" + (f"&start_cursor={cursor}" if cursor else "")
        res = notion_req(f"blocks/{block_id}/children{qs}", token)
        blocks.extend(res.get("results", []))
        if not res.get("has_more"):
            break
        cursor = res.get("next_cursor")
    return blocks


def download_and_optimize(url: str, slug: str, idx: int, prefix: str = "") -> str:
    NOTION_MEDIA.mkdir(parents=True, exist_ok=True)
    stem = f"{slug}-{prefix}{idx}"
    raw_path = NOTION_MEDIA / f"{stem}.raw"
    out_path = NOTION_MEDIA / f"{stem}.jpg"
    urllib.request.urlretrieve(url, raw_path)
    # Try Pillow first (Linux/GitHub Actions), fallback to macOS sips
    try:
        from PIL import Image  # type: ignore

        with Image.open(raw_path) as im:
            im = im.convert("RGB")
            im.thumbnail((1600, 1600))
            im.save(out_path, "JPEG", quality=82, optimize=True)
    except Exception:
        try:
            subprocess.run(
                ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82", "-Z", "1600", str(raw_path), "--out", str(out_path)],
                check=True,
                capture_output=True,
            )
        except Exception:
            raw_path.rename(out_path)
    if raw_path.exists():
        raw_path.unlink(missing_ok=True)
    return f"media/notion/{out_path.name}"


def parse_work_content(page_id: str, slug: str, token: str) -> dict:
    blocks = get_blocks(page_id, token)
    photos: list[dict] = []
    process_photos: list[dict] = []
    en_paras: list[str] = []
    de_paras: list[str] = []
    photo_zone: str | None = None

    for b in blocks:
        btype = b.get("type")
        # Stop immediately at horizontal divider or Studio heading
        if btype == "divider":
            break
        if btype in ("heading_1", "heading_2", "heading_3"):
            heading_txt = rich_text_plain(b[btype].get("rich_text", []))
            if "🔒" in heading_txt or "Студия" in heading_txt:
                break
            if "Фото для сайта" in heading_txt:
                photo_zone = "gallery"
            elif "Процесс" in heading_txt:
                photo_zone = "process"
            elif "Текст" in heading_txt:
                photo_zone = None

            # Toggle headings containing EN / DE translations
            if b[btype].get("is_toggleable") and b.get("has_children"):
                children = get_blocks(b["id"], token)
                target = None
                if "EN" in heading_txt:
                    target = en_paras
                elif "DE" in heading_txt:
                    target = de_paras
                if target is not None:
                    for ch in children:
                        if ch.get("type") == "paragraph":
                            txt = rich_text_plain(ch["paragraph"].get("rich_text", []))
                            if txt and not txt.startswith("(пока пусто"):
                                target.append(txt)
        elif btype == "toggle" and b.get("has_children"):
            toggle_txt = rich_text_plain(b["toggle"].get("rich_text", []))
            target = None
            if "EN" in toggle_txt:
                target = en_paras
            elif "DE" in toggle_txt:
                target = de_paras
            if target is not None:
                children = get_blocks(b["id"], token)
                for ch in children:
                    if ch.get("type") == "paragraph":
                        txt = rich_text_plain(ch["paragraph"].get("rich_text", []))
                        if txt and not txt.startswith("(пока пусто"):
                            target.append(txt)
        elif btype == "image" and photo_zone in ("gallery", "process"):
            img = b["image"]
            url = img.get("file", {}).get("url") or img.get("external", {}).get("url")
            cap = rich_text_plain(img.get("caption", []))
            if url:
                target_list = photos if photo_zone == "gallery" else process_photos
                pfx = "" if photo_zone == "gallery" else "p"
                local_src = download_and_optimize(url, slug, len(target_list) + 1, prefix=pfx)
                target_list.append({"src": local_src, "cap": {"en": cap, "de": cap}})
        elif btype in ("video", "embed") and photo_zone in ("gallery", "process"):
            vid = b[btype]
            vurl = vid.get("external", {}).get("url") or vid.get("url") or ""
            cap = rich_text_plain(vid.get("caption", []))
            if vurl:
                target_list = photos if photo_zone == "gallery" else process_photos
                target_list.append({"type": "video", "url": vurl, "cap": {"en": cap, "de": cap}})

    return {"gallery": photos, "process": process_photos, "en": en_paras, "de": de_paras}


def map_stage(notion_status: str) -> str:
    s = (notion_status or "").lower()
    if "реализ" in s or "ready" in s:
        return "realized"
    if "работ" in s or "progress" in s:
        return "in-progress"
    return "concept"


def main() -> None:
    token = os.environ.get("NOTION_TOKEN", "").strip()
    if not token:
        print("NOTION_TOKEN not set — keeping existing data/portfolio.json.")
        return

    existing = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    existing_by_slug = {w["slug"]: w for w in existing.get("works", [])}

    # 1. Sync Cycles
    cycles_res = query_db(
        CYCLES_DB_ID,
        CYCLES_DS_ID,
        token,
        body={"sorts": [{"property": "Порядок", "direction": "ascending"}]},
    )
    romans = ["I", "II", "III", "IV", "V", "VI"]
    cycles = []
    for idx, row in enumerate(cycles_res.get("results", [])):
        props = row.get("properties", {})
        published = props.get("На сайт", {}).get("checkbox", False)
        name = rich_text_plain(props.get("Название", {}).get("title", []))
        slug = rich_text_plain(props.get("Slug", {}).get("rich_text", [])) or re.sub(r"\W+", "-", name.lower())
        desc_en = rich_text_plain(props.get("Описание (EN)", {}).get("rich_text", []))
        desc_de = rich_text_plain(props.get("Описание (DE)", {}).get("rich_text", []))
        cycles.append(
            {
                "id": slug,
                "name": name,
                "index": romans[idx] if idx < len(romans) else str(idx + 1),
                "published": bool(published),
                "desc": {"en": desc_en, "de": desc_de or desc_en},
            }
        )

    # 2. Sync Published Works
    works_res = query_db(
        WORKS_DB_ID,
        WORKS_DS_ID,
        token,
        body={
            "filter": {"property": "На сайт", "checkbox": {"equals": True}},
            "sorts": [{"property": "Порядок", "direction": "ascending"}],
        },
    )
    works = []
    for row in works_res.get("results", []):
        props = row.get("properties", {})
        title_ru = rich_text_plain(props.get("Название", {}).get("title", []))
        title_en = rich_text_plain(props.get("Название (EN)", {}).get("rich_text", [])) or title_ru
        title_de = rich_text_plain(props.get("Название (DE)", {}).get("rich_text", [])) or title_en
        slug = rich_text_plain(props.get("Slug", {}).get("rich_text", [])) or re.sub(r"\W+", "-", title_en.lower())
        cycle_name = (props.get("Цикл", {}).get("select") or {}).get("name", "around").lower()
        stage = map_stage((props.get("Стадия", {}).get("status") or {}).get("name", ""))
        year_num = props.get("Год", {}).get("number")
        order_num = props.get("Порядок", {}).get("number") or 99
        dims = rich_text_plain(props.get("Размеры", {}).get("rich_text", []))
        mats_ru = rich_text_plain(props.get("Материалы", {}).get("rich_text", []))

        prev = existing_by_slug.get(slug, {})
        parsed = parse_work_content(row["id"], slug, token)

        gallery = parsed["gallery"] if parsed["gallery"] else prev.get("gallery", [])
        process = parsed["process"] if parsed["process"] else prev.get("process", [])
        first_img = next((g["src"] for g in gallery if g.get("src")), "")
        cover = first_img or prev.get("cover", "")
        text_en = parsed["en"] if parsed["en"] else prev.get("text", {}).get("en", [])
        text_de = parsed["de"] if parsed["de"] else prev.get("text", {}).get("de", text_en)

        work_obj = {
            "slug": slug,
            "cycle": cycle_name,
            "order": order_num,
            "stage": stage,
            "year": str(int(year_num)) if year_num else "",
            "title": {"en": title_en, "de": title_de},
            "dimensions": dims or prev.get("dimensions", ""),
            "materials": prev.get("materials", {"en": mats_ru, "de": mats_ru}),
            "cover": cover,
            "gallery": gallery,
            "process": process,
            "text": {"en": text_en, "de": text_de},
        }
        if prev.get("displayNote"):
            work_obj["displayNote"] = prev["displayNote"]
        works.append(work_obj)

    existing["cycles"] = cycles
    existing["works"] = works
    DATA_PATH.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Synced {len(cycles)} cycles and {len(works)} published works from Notion.")


if __name__ == "__main__":
    main()
