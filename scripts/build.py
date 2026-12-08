#!/usr/bin/env python3
"""Static site generator for Torf (Daria Kamyshina) portfolio.
Reads data/portfolio.json and generates index.html and <slug>/index.html pages.
"""

from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "portfolio.json"


def esc(text: str) -> str:
    return html.escape(str(text or ""), quote=True)


def stage_badge(stage: str, year: str) -> str:
    if stage == "realized":
        en = f"Realized · {year}" if year else "Realized"
        de = f"Realisiert · {year}" if year else "Realisiert"
        return (
            f'<span class="badge realized">'
            f'<span data-lang="en">{esc(en)}</span>'
            f'<span data-lang="de">{esc(de)}</span>'
            f'</span>'
        )
    if stage == "in-progress":
        return (
            '<span class="badge">'
            '<span data-lang="en">In Rework</span>'
            '<span data-lang="de">In Überarbeitung</span>'
            '</span>'
        )
    return (
        '<span class="badge">'
        '<span data-lang="en">Concept</span>'
        '<span data-lang="de">Konzept</span>'
        '</span>'
    )


def render_topbar(cycles: list[dict], prefix: str = "") -> str:
    cycle_links = "\n".join(
        f'      <a href="{prefix}index.html#{esc(c["id"])}">{esc(c["name"])}</a>'
        for c in cycles
        if c.get("published", True)
    )
    return f"""  <header class="topbar">
    <a href="{prefix}index.html#top" class="nav-logo">Torf</a>
    <nav class="nav-links">
      <a href="{prefix}index.html#statement">Statement</a>
{cycle_links}
      <a href="{prefix}index.html#cv">CV</a>
    </nav>
    <div class="nav-actions">
      <button class="lang-btn active" data-set-lang="en" type="button">EN</button>
      <button class="lang-btn" data-set-lang="de" type="button">DE</button>
      <button class="pdf-btn" onclick="window.print()" type="button">PDF</button>
    </div>
  </header>"""


def render_footer(artist: dict) -> str:
    return f"""  <footer>
    <div>
      <strong>{esc(artist["name"])} ({esc(artist["moniker"])})</strong> ·
      <span data-lang="en">{esc(artist["location"]["en"])}</span>
      <span data-lang="de">{esc(artist["location"]["de"])}</span>
    </div>
    <div>
      <a href="mailto:{esc(artist["email"])}">{esc(artist["email"])}</a> ·
      <a href="{esc(artist["instagramUrl"])}" target="_blank" rel="noopener">{esc(artist["instagram"])}</a>
    </div>
  </footer>"""


def render_work_card(w: dict) -> str:
    is_real = w.get("stage") == "realized"
    cover = w.get("cover") or ""
    if cover:
        media_html = f'<img src="{esc(cover)}" alt="{esc(w["title"]["en"])}" loading="lazy" />'
    else:
        media_html = f"""<div class="sketch-placeholder">
          <div class="sp-title">
            <span data-lang="en">{esc(w["title"]["en"])}</span>
            <span data-lang="de">{esc(w["title"]["de"])}</span>
          </div>
          <div class="sp-note">
            <span data-lang="en">Sketch in progress</span>
            <span data-lang="de">Skizze in Arbeit</span>
          </div>
        </div>"""

    lead_en = w["text"]["en"][0] if w["text"]["en"] else ""
    lead_de = w["text"]["de"][0] if w["text"]["de"] else ""

    return f"""        <a class="work-plate" href="{esc(w["slug"])}/index.html">
          <div class="plate-frame {"" if is_real else "concept"}">
            {media_html}
          </div>
          <div class="plate-meta">
            <h3 class="plate-title">
              <span data-lang="en">{esc(w["title"]["en"])}</span>
              <span data-lang="de">{esc(w["title"]["de"])}</span>
            </h3>
            {stage_badge(w.get("stage", "concept"), w.get("year", ""))}
          </div>
          <p class="plate-sub" data-lang="en">{esc(lead_en)}</p>
          <p class="plate-sub" data-lang="de">{esc(lead_de)}</p>
        </a>"""


def render_home(data: dict) -> str:
    artist = data["artist"]
    stmt = data["statement"]
    cycles = [c for c in data["cycles"] if c.get("published", True)]
    works = data["works"]

    stmt_en = "\n".join(f'        <p data-lang="en">{esc(p)}</p>' for p in stmt["en"])
    stmt_de = "\n".join(f'        <p data-lang="de">{esc(p)}</p>' for p in stmt["de"])

    cycles_html_parts = []
    for c in cycles:
        c_works = sorted(
            [w for w in works if w["cycle"] == c["id"]],
            key=lambda x: x.get("order", 999),
        )
        realized = [w for w in c_works if w.get("stage") == "realized"]
        concepts = [w for w in c_works if w.get("stage") != "realized"]

        realized_block = (
            f'      <div class="realized-stack">\n'
            + "\n".join(render_work_card(w) for w in realized)
            + "\n      </div>"
            if realized
            else ""
        )
        concepts_block = (
            f'      <div class="concept-grid">\n'
            + "\n".join(render_work_card(w) for w in concepts)
            + "\n      </div>"
            if concepts
            else ""
        )

        cycles_html_parts.append(
            f"""  <section class="cycle-block" id="{esc(c["id"])}">
    <div class="cycle-head">
      <h2 class="cycle-title"><span class="cycle-num">{esc(c["index"])}</span>{esc(c["name"])}</h2>
      <p class="cycle-desc" data-lang="en">{esc(c["desc"]["en"])}</p>
      <p class="cycle-desc" data-lang="de">{esc(c["desc"]["de"])}</p>
    </div>
{realized_block}
{concepts_block}
  </section>"""
        )

    def render_cv_lang(lang_code: str) -> str:
        groups = []
        for g in data["cv"][lang_code]:
            rows = "\n".join(
                f'        <div class="cv-row"><strong>{esc(i["head"])}</strong><span>{esc(i["sub"])}</span></div>'
                for i in g["items"]
            )
            groups.append(f'      <div class="cv-group">\n        <h3>{esc(g["title"])}</h3>\n{rows}\n      </div>')
        return f'    <div class="cv-grid" data-lang="{lang_code}">\n' + "\n".join(groups) + "\n    </div>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(artist["moniker"])} | {esc(artist["name"])}</title>
  <link rel="stylesheet" href="src/styles.css" />
</head>
<body class="page-home">
{render_topbar(cycles, prefix="")}

  <section class="hero" id="top">
    <div class="hero-bg"></div>
    <div class="hero-inner">
      <div class="hero-sign">{esc(artist["moniker"])}</div>
      <div class="hero-meta">
        <div class="hero-name">{esc(artist["name"])}</div>
        <div class="hero-tags">
          <span data-lang="en">{esc(artist["tags"]["en"])}</span>
          <span data-lang="de">{esc(artist["tags"]["de"])}</span>
        </div>
        <div class="hero-loc">
          <span data-lang="en">{esc(artist["location"]["en"])}</span>
          <span data-lang="de">{esc(artist["location"]["de"])}</span>
        </div>
      </div>
    </div>
  </section>

  <section class="section" id="statement">
    <div class="eyebrow">Artist Statement</div>
    <div class="statement-grid">
      <div class="statement-lead">
        <span data-lang="en">{esc(stmt["lead"]["en"])}</span>
        <span data-lang="de">{esc(stmt["lead"]["de"])}</span>
      </div>
      <div class="statement-body">
{stmt_en}
{stmt_de}
      </div>
    </div>
  </section>

{chr(10).join(cycles_html_parts)}

  <section class="section" id="cv" style="border-top: 1px solid var(--line);">
    <div class="eyebrow">CV · Biography</div>
{render_cv_lang("en")}
{render_cv_lang("de")}
  </section>

{render_footer(artist)}
  <script src="src/app.js"></script>
</body>
</html>
"""


def to_embed_url(url: str) -> str:
    if "vimeo.com/" in url and "player.vimeo.com" not in url:
        vid_id = url.rstrip("/").split("/")[-1].split("?")[0]
        return f"https://player.vimeo.com/video/{vid_id}?title=0&byline=0&portrait=0"
    if "youtu.be/" in url:
        vid_id = url.rstrip("/").split("/")[-1].split("?")[0]
        return f"https://www.youtube-nocookie.com/embed/{vid_id}"
    if "youtube.com/watch" in url and "v=" in url:
        vid_id = url.split("v=")[1].split("&")[0]
        return f"https://www.youtube-nocookie.com/embed/{vid_id}"
    return url


def render_video_element(v: dict) -> str:
    if v.get("src"):
        vsrc = "../" + v["src"]
        return (
            f'<video class="video-player" controls muted playsinline preload="metadata" src="{esc(vsrc)}"></video>'
        )
    embed = to_embed_url(v.get("url", ""))
    return (
        '<div style="position:relative;padding-bottom:56.25%;height:0;overflow:hidden;background:#111;">'
        f'<iframe src="{esc(embed)}" style="position:absolute;top:0;left:0;width:100%;height:100%;border:0;" '
        'allow="autoplay; fullscreen; picture-in-picture" allowfullscreen loading="lazy"></iframe>'
        "</div>"
    )


def render_work_page(data: dict, w: dict, prev_w: dict, next_w: dict) -> str:
    artist = data["artist"]
    cycles = [c for c in data["cycles"] if c.get("published", True)]
    cycle = next((c for c in cycles if c["id"] == w["cycle"]), {"id": w["cycle"], "name": w["cycle"].title()})

    prose_en = "\n".join(f'          <p data-lang="en">{esc(p)}</p>' for p in w["text"]["en"])
    prose_de = "\n".join(f'          <p data-lang="de">{esc(p)}</p>' for p in w["text"]["de"])

    raw_gallery = w.get("gallery") or []
    ext_videos = [g for g in raw_gallery if g.get("type") == "video" and not g.get("src")]
    gallery = [g for g in raw_gallery if g.get("src")]

    videos_html = ""
    if ext_videos:
        vblocks = []
        for v in ext_videos:
            cap_en = v.get("cap", {}).get("en", "")
            cap_de = v.get("cap", {}).get("de", "")
            cap_html = (
                f'<div class="gallery-cap"><span data-lang="en">{esc(cap_en)}</span>'
                f'<span data-lang="de">{esc(cap_de)}</span></div>'
                if (cap_en or cap_de)
                else ""
            )
            vblocks.append(
                f"""        <div class="video-wrap">
          {render_video_element(v)}
          {cap_html}
        </div>"""
            )
        videos_html = '<div class="main-videos">\n' + "\n".join(vblocks) + "\n        </div>"
    is_concept = w.get("stage") != "realized"
    concept_cls = " concept" if is_concept else ""
    if gallery:
        first = gallery[0]
        first_is_vid = first.get("type") == "video"
        first_src = "../" + first["src"]
        first_cap_en = first.get("cap", {}).get("en", "")
        first_cap_de = first.get("cap", {}).get("de", "")
        thumbs_html = ""
        if len(gallery) > 1:
            thumb_btns = []
            for i, g in enumerate(gallery):
                is_vid = g.get("type") == "video"
                src = "../" + g["src"]
                cap_en = g.get("cap", {}).get("en", "")
                cap_de = g.get("cap", {}).get("de", "")
                active_cls = " active" if i == 0 else ""
                vid_cls = " is-video" if is_vid else ""
                dtype = "video" if is_vid else "image"
                if is_vid:
                    inner = f'<video muted playsinline preload="metadata" src="{esc(src)}#t=0.2"></video><span class="play-dot" aria-hidden="true">▶</span>'
                else:
                    inner = f'<img src="{esc(src)}" alt="{esc(w["title"]["en"])} — {i + 1}" loading="lazy" />'
                thumb_btns.append(
                    f"""          <button class="gallery-thumb{concept_cls}{vid_cls}{active_cls}" type="button" data-idx="{i}" data-type="{dtype}" data-src="{esc(src)}" data-cap-en="{esc(cap_en)}" data-cap-de="{esc(cap_de)}" aria-label="Media {i + 1}">
            {inner}
          </button>"""
                )
            thumbs_html = '<div class="gallery-thumbs" id="galleryThumbs">\n' + "\n".join(thumb_btns) + "\n        </div>"

        img_style = ' style="display:none;"' if first_is_vid else ""
        vid_style = "" if first_is_vid else ' style="display:none;"'
        img_src_attr = "" if first_is_vid else first_src
        vid_src_attr = first_src if first_is_vid else ""
        first_dtype = "video" if first_is_vid else "image"

        gallery_html = f"""      <div class="gallery-viewer" id="galleryViewer">
        <div class="gallery-stage{concept_cls}" id="galleryStage" data-type="{first_dtype}" data-src="{esc(first_src)}" data-cap-en="{esc(first_cap_en)}" data-cap-de="{esc(first_cap_de)}">
          <img id="galleryMain" src="{esc(img_src_attr)}" alt="{esc(w["title"]["en"])}"{img_style} />
          <video id="galleryVideo" class="stage-video" controls muted playsinline loop preload="metadata" src="{esc(vid_src_attr)}"{vid_style}></video>
        </div>
        <div class="gallery-cap">
          <span id="galleryCap">
            <span data-lang="en">{esc(first_cap_en)}</span>
            <span data-lang="de">{esc(first_cap_de)}</span>
          </span>
          <span>
            <span data-lang="en">Click image to enlarge</span>
            <span data-lang="de">Zum Vergrößern klicken</span>
          </span>
        </div>
        {thumbs_html}
        {videos_html}
      </div>"""
    else:
        gallery_html = f"""      <div class="plate-frame concept" style="aspect-ratio: 4/3;">
        <div class="sketch-placeholder">
          <div class="sp-title">
            <span data-lang="en">{esc(w["title"]["en"])}</span>
            <span data-lang="de">{esc(w["title"]["de"])}</span>
          </div>
          <div class="sp-note">
            <span data-lang="en">Visual sketch in progress</span>
            <span data-lang="de">Visuelle Skizze in Arbeit</span>
          </div>
        </div>
      </div>"""

    display_note_html = ""
    if w.get("displayNote"):
        display_note_html = f"""          <div class="spec-row">
            <span class="spec-key"><span data-lang="en">Notes</span><span data-lang="de">Hinweis</span></span>
            <span>
              <span data-lang="en">{esc(w["displayNote"]["en"])}</span>
              <span data-lang="de">{esc(w["displayNote"]["de"])}</span>
            </span>
          </div>"""

    year_en = w.get("year") or ("In Rework" if w.get("stage") == "in-progress" else "Concept / Proposal")
    year_de = w.get("year") or ("In Überarbeitung" if w.get("stage") == "in-progress" else "Konzept / Entwurf")

    raw_process = w.get("process") or []
    proc_ext_videos = [p for p in raw_process if p.get("type") == "video" and not p.get("src")]
    proc_items = [p for p in raw_process if p.get("src")]
    process_html = ""
    if proc_items or proc_ext_videos:
        p_cards = []
        for i, p in enumerate(proc_items):
            is_vid = p.get("type") == "video"
            psrc = "../" + p["src"]
            pcap_en = p.get("cap", {}).get("en", "")
            pcap_de = p.get("cap", {}).get("de", "")
            cap_block = (
                f'<div class="process-cap"><span data-lang="en">{esc(pcap_en)}</span>'
                f'<span data-lang="de">{esc(pcap_de)}</span></div>'
                if (pcap_en or pcap_de)
                else ""
            )
            vid_cls = " is-video" if is_vid else ""
            dtype = "video" if is_vid else "image"
            if is_vid:
                inner = f'<video muted playsinline preload="metadata" src="{esc(psrc)}#t=0.2"></video><span class="play-dot" aria-hidden="true">▶</span>'
            else:
                inner = f'<img src="{esc(psrc)}" alt="{esc(w["title"]["en"])} — process {i + 1}" loading="lazy" />'
            p_cards.append(
                f"""        <figure class="process-card">
          <button class="process-item{vid_cls}" type="button" data-type="{dtype}" data-src="{esc(psrc)}" data-cap-en="{esc(pcap_en)}" data-cap-de="{esc(pcap_de)}" aria-label="Process media {i + 1}">
            {inner}
          </button>
          {cap_block}
        </figure>"""
            )
        p_vids = []
        for v in proc_ext_videos:
            pcap_en = v.get("cap", {}).get("en", "")
            pcap_de = v.get("cap", {}).get("de", "")
            cap_block = (
                f'<div class="process-cap"><span data-lang="en">{esc(pcap_en)}</span>'
                f'<span data-lang="de">{esc(pcap_de)}</span></div>'
                if (pcap_en or pcap_de)
                else ""
            )
            p_vids.append(
                f"""        <div class="process-video">
          {render_video_element(v)}
          {cap_block}
        </div>"""
            )
        grid_html = f'<div class="process-grid">\n' + "\n".join(p_cards) + "\n      </div>" if p_cards else ""
        vids_html = f'<div class="process-videos">\n' + "\n".join(p_vids) + "\n      </div>" if p_vids else ""
        process_html = f"""    <section class="process-section" id="process">
      <div class="eyebrow">
        <span data-lang="en">Process &amp; Documentation</span>
        <span data-lang="de">Prozess &amp; Dokumentation</span>
      </div>
      {grid_html}
      {vids_html}
    </section>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(w["title"]["en"])} — {esc(artist["moniker"])}</title>
  <link rel="stylesheet" href="../src/styles.css" />
</head>
<body class="page-work">
{render_topbar(cycles, prefix="../")}

  <main class="work-main">
    <div class="work-crumb">
      <a href="../index.html#{esc(cycle["id"])}">← {esc(cycle["name"])}</a>
      <span>{esc(cycle["name"])}</span>
    </div>

    <header class="work-header">
      {stage_badge(w.get("stage", "concept"), w.get("year", ""))}
      <h1 class="work-h1">
        <span data-lang="en">{esc(w["title"]["en"])}</span>
        <span data-lang="de">{esc(w["title"]["de"])}</span>
      </h1>
    </header>

    <div class="work-layout">
      {gallery_html}

      <div class="work-sticky">
        <div class="work-prose">
{prose_en}
{prose_de}
        </div>
        <div class="specs-box">
          <div class="spec-row">
            <span class="spec-key"><span data-lang="en">Year / Stage</span><span data-lang="de">Jahr / Stand</span></span>
            <span>
              <span data-lang="en">{esc(year_en)}</span>
              <span data-lang="de">{esc(year_de)}</span>
            </span>
          </div>
          <div class="spec-row">
            <span class="spec-key"><span data-lang="en">Dimensions</span><span data-lang="de">Maße</span></span>
            <span>{esc(w.get("dimensions") or "—")}</span>
          </div>
          <div class="spec-row">
            <span class="spec-key"><span data-lang="en">Materials</span><span data-lang="de">Materialien</span></span>
            <span>
              <span data-lang="en">{esc(w["materials"]["en"])}</span>
              <span data-lang="de">{esc(w["materials"]["de"])}</span>
            </span>
          </div>
{display_note_html}
        </div>
      </div>
    </div>

{process_html}

    <nav class="work-pager">
      <a href="../{esc(prev_w["slug"])}/index.html">
        ← <span data-lang="en">{esc(prev_w["title"]["en"])}</span><span data-lang="de">{esc(prev_w["title"]["de"])}</span>
      </a>
      <a href="../index.html#{esc(cycle["id"])}">
        <span data-lang="en">All works</span><span data-lang="de">Alle Arbeiten</span>
      </a>
      <a href="../{esc(next_w["slug"])}/index.html">
        <span data-lang="en">{esc(next_w["title"]["en"])}</span><span data-lang="de">{esc(next_w["title"]["de"])}</span> →
      </a>
    </nav>
  </main>

  <div class="lightbox" id="lightbox" aria-hidden="true">
    <div class="lb-controls">
      <button class="lb-btn" id="lbPrev" type="button">←</button>
      <button class="lb-btn" id="lbNext" type="button">→</button>
      <button class="lb-btn" id="lbClose" type="button">✕</button>
    </div>
    <img id="lbImg" src="" alt="" />
    <video id="lbVideo" controls muted playsinline loop style="display:none;"></video>
    <div class="lb-cap" id="lbCap"></div>
  </div>

{render_footer(artist)}
  <script src="../src/app.js"></script>
</body>
</html>
"""


def main() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    (ROOT / "index.html").write_text(render_home(data), encoding="utf-8")

    # Build ordered list of published works across published cycles
    published_cycle_ids = [c["id"] for c in data["cycles"] if c.get("published", True)]
    ordered_works = []
    for cid in published_cycle_ids:
        ordered_works.extend(
            sorted([w for w in data["works"] if w["cycle"] == cid], key=lambda x: x.get("order", 999))
        )

    for idx, w in enumerate(ordered_works):
        prev_w = ordered_works[(idx - 1) % len(ordered_works)]
        next_w = ordered_works[(idx + 1) % len(ordered_works)]
        out_dir = ROOT / w["slug"]
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(render_work_page(data, w, prev_w, next_w), encoding="utf-8")

    print(f"Built index.html + {len(ordered_works)} work pages.")


if __name__ == "__main__":
    main()
