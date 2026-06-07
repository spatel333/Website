import os
import sys
from pathlib import Path
from typing import Optional

import frontmatter
import markdown
import requests

CONTENT_DIR = Path("content")


def get_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value.rstrip("/")


def wp_auth():
    user = get_env("WORDPRESS_USER")
    password = get_env("WORDPRESS_APP_PASSWORD")
    return (user, password)


def find_existing_post_by_slug(
    wp_url: str,
    auth,
    slug: str,
    content_type: str,
) -> Optional[int]:
    endpoint_type = "posts" if content_type == "post" else "pages"
    url = f"{wp_url}/wp-json/wp/v2/{endpoint_type}"

    response = requests.get(
        url,
        params={
            "slug": slug,
            "status": "draft,publish,pending,private",
            "context": "edit",
        },
        auth=auth,
        timeout=30,
    )
    response.raise_for_status()

    results = response.json()
    if not results:
        return None

    return results[0]["id"]


def markdown_to_html(md_text: str) -> str:
    return markdown.markdown(
        md_text,
        extensions=[
            "extra",
            "tables",
            "toc",
        ],
    )


def publish_markdown_file(path: Path, wp_url: str, auth, dry_run: bool = False):
    post = frontmatter.load(path)
    meta = post.metadata

    title = meta["title"]
    slug = meta["slug"]
    status = meta.get("status", "draft")
    content_type = meta.get("type", "post")

    endpoint_type = "posts" if content_type == "post" else "pages"

    html_content = markdown_to_html(post.content)

    payload = {
        "title": title,
        "slug": slug,
        "status": status,
        "content": html_content,
    }

    if "excerpt" in meta:
        payload["excerpt"] = meta["excerpt"]

    existing_id = find_existing_post_by_slug(
        wp_url=wp_url,
        auth=auth,
        slug=slug,
        content_type=content_type,
    )

    if existing_id:
        url = f"{wp_url}/wp-json/wp/v2/{endpoint_type}/{existing_id}"
        action = "update"
    else:
        url = f"{wp_url}/wp-json/wp/v2/{endpoint_type}"
        action = "create"

    print(f"{path}: preparing to {action} WordPress {content_type}: {title}")

    if dry_run:
        print(f"[DRY RUN] Would {action}: {url}")
        print(f"[DRY RUN] Payload keys: {list(payload.keys())}")
        return

    response = requests.post(
        url,
        json=payload,
        auth=auth,
        timeout=30,
    )

    response.raise_for_status()
    result = response.json()

    print(
        f"{path}: successfully {action}d WordPress {content_type} "
        f"ID {result.get('id')} at {result.get('link')}"
    )


def main():
    wp_url = get_env("WORDPRESS_URL")
    auth = wp_auth()

    dry_run = os.getenv("DRY_RUN", "false").lower() == "true"

    md_files = list(CONTENT_DIR.glob("*.md"))

    if not md_files:
        print("No Markdown files found.")
        return 0

    for md_file in md_files:
        publish_markdown_file(md_file, wp_url, auth, dry_run=dry_run)

    return 0


if __name__ == "__main__":
    sys.exit(main())
