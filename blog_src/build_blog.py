#!/usr/bin/env python3
"""
Build script for the blog section of the site.

Usage:
    python3 blog_src/build_blog.py

What it does:
    1. Reads every .md file in blog_src/posts/
    2. Parses front matter (title, date) + Markdown body
    3. Generates blog/posts/<slug>.html for each post
    4. Generates blog/index.html listing all posts
    5. Updates the "Latest Blog" teaser cards on the main index.html

To add a new post:
    1. Copy an existing file in blog_src/posts/, e.g. 2026-09-01-welcome.md
    2. Rename it (the date in the filename is just for your own sorting —
       the real date used for ordering comes from the front matter).
    3. Edit the front matter (title, date) and write the body in Markdown.
    4. Run: python3 blog_src/build_blog.py
       from the site root (the folder containing index.html).
"""
import re
import sys
from pathlib import Path
from datetime import datetime

import markdown
import yaml

ROOT = Path(__file__).resolve().parent.parent
POSTS_SRC = Path(__file__).resolve().parent / "posts"
TEMPLATE_POST = (Path(__file__).resolve().parent / "template_post.html").read_text(encoding="utf-8")
TEMPLATE_INDEX = (Path(__file__).resolve().parent / "template_index.html").read_text(encoding="utf-8")
OUT_POSTS_DIR = ROOT / "blog" / "posts"
OUT_INDEX = ROOT / "blog" / "index.html"
MAIN_INDEX = ROOT / "index.html"
TEASER_COUNT = 3
TEASER_IMAGES = ["img/blog-1.jpg", "img/blog-2.jpg", "img/blog-3.jpg"]

FRONT_MATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)


def slugify(text):
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def load_post(path):
    raw = path.read_text(encoding="utf-8")
    m = FRONT_MATTER_RE.match(raw)
    if not m:
        raise ValueError(f"{path.name}: missing front matter (--- ... ---)")
    meta = yaml.safe_load(m.group(1)) or {}
    body_md = m.group(2)

    if "title" not in meta or "date" not in meta:
        raise ValueError(f"{path.name}: front matter needs 'title' and 'date'")

    date_obj = meta["date"]
    if isinstance(date_obj, str):
        date_obj = datetime.strptime(date_obj, "%Y-%m-%d").date()

    slug = meta.get("slug") or slugify(meta["title"])
    body_html = markdown.markdown(body_md.strip(), extensions=["extra"])

    return {
        "title": meta["title"],
        "date": date_obj,
        "date_display": date_obj.strftime("%d %B %Y"),
        "slug": slug,
        "body_html": body_html,
    }


def build_rail_items(posts, active_slug=None, prefix=""):
    items = []
    for p in posts:
        active = " active" if p["slug"] == active_slug else ""
        items.append(
            f'        <li><a class="post-link{active}" '
            f'href="{prefix}{p["slug"]}.html">{p["title"]}'
            f'<span class="date">{p["date_display"]}</span></a></li>'
        )
    return "\n".join(items)


def build_index_list(posts):
    cards = ['    <div class="row">']
    for p in posts:
        cards.append(
            '      <div class="col-12 mb-3">'
            f'<a class="blog-teaser-card" href="posts/{p["slug"]}.html">'
            f'<span class="date">{p["date_display"]}</span>'
            f'<h5 class="font-weight-bold mb-0 mt-1">{p["title"]}</h5>'
            "</a></div>"
        )
    cards.append("    </div>")
    return "\n".join(cards)


def main():
    md_files = sorted(POSTS_SRC.glob("*.md"))
    if not md_files:
        print("No .md posts found in blog_src/posts/", file=sys.stderr)
        sys.exit(1)

    posts = [load_post(p) for p in md_files]
    posts.sort(key=lambda p: p["date"], reverse=True)

    OUT_POSTS_DIR.mkdir(parents=True, exist_ok=True)

    for i, post in enumerate(posts):
        rail_items = build_rail_items(posts, active_slug=post["slug"], prefix="")
        prev_link = f'<a href="{posts[i+1]["slug"]}.html">&larr; {posts[i+1]["title"]}</a>' if i + 1 < len(posts) else ""
        next_link = f'<a href="{posts[i-1]["slug"]}.html">{posts[i-1]["title"]} &rarr;</a>' if i > 0 else ""

        html = (
            TEMPLATE_POST
            .replace("{{TITLE}}", post["title"])
            .replace("{{DATE_DISPLAY}}", post["date_display"])
            .replace("{{BODY}}", post["body_html"])
            .replace("{{RAIL_ITEMS}}", rail_items)
            .replace("{{PREV_LINK}}", prev_link)
            .replace("{{NEXT_LINK}}", next_link)
        )
        out_path = OUT_POSTS_DIR / f'{post["slug"]}.html'
        out_path.write_text(html, encoding="utf-8")
        print(f"wrote {out_path.relative_to(ROOT)}")

    rail_items = build_rail_items(posts, active_slug=None, prefix="posts/")
    index_list = build_index_list(posts)
    index_html = (
        TEMPLATE_INDEX
        .replace("{{RAIL_ITEMS}}", rail_items)
        .replace("{{INDEX_LIST}}", index_list)
    )
    OUT_INDEX.write_text(index_html, encoding="utf-8")
    print(f"wrote {OUT_INDEX.relative_to(ROOT)}")

    if MAIN_INDEX.exists():
        main_html = MAIN_INDEX.read_text(encoding="utf-8")
        cards = []
        for i, post in enumerate(posts[:TEASER_COUNT]):
            img = TEASER_IMAGES[i % len(TEASER_IMAGES)]
            cards.append(f'''                <div class="col-lg-4 mb-5">
                    <div class="position-relative mb-4">
                        <img class="img-fluid rounded w-100" src="{img}" alt="">
                        <div class="blog-date">
                            <h4 class="font-weight-bold mb-n1">{post["date"].strftime("%d")}</h4>
                            <small class="text-white text-uppercase">{post["date"].strftime("%b")}</small>
                        </div>
                    </div>
                    <h5 class="font-weight-medium mb-4">{post["title"]}</h5>
                    <a class="btn btn-sm btn-outline-primary py-2" href="blog/posts/{post["slug"]}.html">Read More</a>
                </div>''')
        teaser_html = "\n".join(cards)

        new_main_html = re.sub(
            r'(<!-- BLOG_TEASER_START -->)(.*?)(<!-- BLOG_TEASER_END -->)',
            lambda m: m.group(1) + "\n" + teaser_html + "\n            " + m.group(3),
            main_html,
            flags=re.DOTALL,
        )
        MAIN_INDEX.write_text(new_main_html, encoding="utf-8")
        print(f"updated teaser cards in {MAIN_INDEX.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
