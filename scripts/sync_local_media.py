#!/usr/bin/env python3
"""Syncs photos & videos from Desktop/Искусство/Портфолио — медиа для сайта into the portfolio repo,
optimizes new/changed files using content-hashed filenames (immune to reordering & browser cache),
rebuilds HTML, and pushes to GitHub.

Safety rules:
- If a work folder has 01_main / 02_process subfolders, ONLY files inside those subfolders are synced.
  Loose files in the work folder root are treated as private archive and ignored.
- Empty work folders do NOT wipe existing site media.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

SRC_ROOT = Path("/Users/dariakamyshina/Desktop/Искусство/Портфолио — медиа для сайта")
REPO = Path(__file__).resolve().parent.parent
MEDIA_DIR = REPO / "media"
DATA_PATH = REPO / "data" / "portfolio.json"

IMG_EXTS = {".jpg", ".jpeg", ".png", ".heic", ".webp"}
VID_EXTS = {".mov", ".mp4", ".m4v"}


def extract_slug(folder_name: str) -> str:
    name = folder_name.split("(")[0].strip()
    name = re.sub(r"^\d+[_.\-\s]+", "", name).strip()
    return name.lower()


def file_hash8(path: Path) -> str:
    """Fast content fingerprint (first 256KB + last 256KB + size) so renames/moves keep the same hash."""
    h = hashlib.sha1()
    sz = path.stat().st_size
    h.update(str(sz).encode("ascii"))
    with path.open("rb") as fh:
        h.update(fh.read(262144))
        if sz > 262144:
            fh.seek(max(0, sz - 262144))
            h.update(fh.read(262144))
    return h.hexdigest()[:8]


def convert_image(src: Path, dst: Path) -> None:
    subprocess.run(
        [
            "sips",
            "-s", "format", "jpeg",
            "-s", "formatOptions", "82",
            "-Z", "1600",
            str(src),
            "--out", str(dst),
        ],
        check=True,
        capture_output=True,
    )


def convert_video(src: Path, dst: Path) -> None:
    if dst.exists():
        dst.unlink()
    subprocess.run(
        [
            "/usr/bin/avconvert",
            "--preset", "Preset1280x720",
            "--source", str(src),
            "--output", str(dst),
            "--replace",
        ],
        check=True,
        capture_output=True,
    )
    if dst.stat().st_size > 14 * 1024 * 1024:
        subprocess.run(
            [
                "/usr/bin/avconvert",
                "--preset", "Preset960x540",
                "--source", str(src),
                "--output", str(dst),
                "--replace",
            ],
            check=True,
            capture_output=True,
        )


def list_media_files(folder: Path) -> list[Path]:
    if not folder.exists() or not folder.is_dir():
        return []
    return sorted(
        [
            f
            for f in folder.iterdir()
            if f.is_file() and not f.name.startswith(".") and f.suffix.lower() in (IMG_EXTS | VID_EXTS)
        ]
    )


def process_files(files: list[Path], slug: str) -> list[dict]:
    items: list[dict] = []
    for f in files:
        ext = f.suffix.lower()
        fh = file_hash8(f)

        if ext in IMG_EXTS:
            dst = MEDIA_DIR / f"{slug}-{fh}.jpg"
            if dst.exists():
                print(f"  [готово] {f.name} -> {dst.name}")
            else:
                print(f"  [фото] {f.name} -> {dst.name} ...")
                convert_image(f, dst)
            items.append({"src": f"media/{dst.name}", "cap": {"en": "", "de": ""}})
        elif ext in VID_EXTS:
            dst = MEDIA_DIR / f"{slug}-{fh}.mp4"
            if dst.exists():
                print(f"  [готово] {f.name} -> {dst.name}")
            else:
                print(f"  [видео] {f.name} -> {dst.name} (сжимаю, подожди пару секунд)...")
                convert_video(f, dst)
            items.append({"type": "video", "src": f"media/{dst.name}", "cap": {"en": "", "de": ""}})
    return items


def main() -> None:
    if not SRC_ROOT.exists():
        print(f"Ошибка: не найдена папка {SRC_ROOT}")
        sys.exit(1)

    print("1. Проверяю папки с медиа на рабочем столе...")
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    works_by_slug = {w["slug"]: w for w in data["works"]}

    for cycle_dir in sorted(SRC_ROOT.iterdir()):
        if not cycle_dir.is_dir() or cycle_dir.name.startswith("."):
            continue
        for work_dir in sorted(cycle_dir.iterdir()):
            if not work_dir.is_dir() or work_dir.name.startswith("."):
                continue
            slug = extract_slug(work_dir.name)
            if slug not in works_by_slug:
                continue

            main_dir = work_dir / "01_main"
            proc_dir = work_dir / "02_process"
            has_subfolders = main_dir.exists() or proc_dir.exists()

            if has_subfolders:
                main_files = list_media_files(main_dir)
                proc_files = list_media_files(proc_dir)
            else:
                main_files = list_media_files(work_dir)
                proc_files = []

            if not main_files and not proc_files:
                continue

            print(f"\nРабота: {slug}")
            w = works_by_slug[slug]
            if main_files:
                gallery = process_files(main_files, slug)
                first_img = next((g["src"] for g in gallery if g.get("type") != "video" and g.get("src")), "")
                if first_img:
                    w["cover"] = first_img
                w["gallery"] = gallery
            if proc_files:
                w["process"] = process_files(proc_files, slug)
            elif has_subfolders:
                w["process"] = []

    DATA_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Clean unused media files
    used = {"media/torf_hero.jpg"}
    for w in data["works"]:
        if w.get("cover"):
            used.add(w["cover"])
        for g in w.get("gallery", []):
            if g.get("src"):
                used.add(g["src"])
        for p in w.get("process", []):
            if p.get("src"):
                used.add(p["src"])
    for f in MEDIA_DIR.iterdir():
        if f.is_file() and f"media/{f.name}" not in used:
            f.unlink()

    print("\n2. Пересобираю страницы сайта...")
    subprocess.run([sys.executable, str(REPO / "scripts" / "build.py")], check=True)

    print("\n3. Проверяю изменения и отправляю на GitHub...")
    status = subprocess.run(
        ["git", "-C", str(REPO), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()

    if not status:
        print("\n✅ Новых изменений нет — на сайте уже самая свежая версия!")
        return

    subprocess.run(["git", "-C", str(REPO), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(REPO), "commit", "-m", "Update portfolio media from Desktop"], check=True)
    subprocess.run(["git", "-C", str(REPO), "push", "origin", "main"], check=True)
    print("\n✅ Готово! Через ~30 секунд сайт обновится:")
    print("   https://daria-kamyshina.github.io/portfolio/")


if __name__ == "__main__":
    main()
