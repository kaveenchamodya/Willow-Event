from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

PAGE_URL = "https://www.primevideo.com/region/na/storefront/subscription/willowtvca"
OUT_JSON = Path("upcoming_matches.json")
IMAGE_DIR = Path("thumbnails")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept-Language": "en-CA,en;q=0.9",
}

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def pick_jpeg(card) -> str | None:
    # Prefer a large JPEG candidate from <picture>; the img src is a fallback.
    candidates: list[tuple[int, str]] = []
    for source in card.select('picture source[type="image/jpeg"]'):
        for candidate in source.get("srcset", "").split(","):
            bits = candidate.strip().rsplit(None, 1)
            if not bits:
                continue
            url = bits[0]
            width_match = re.search(r"(\\d+)w$", bits[1]) if len(bits) == 2 else None
            candidates.append((int(width_match.group(1)) if width_match else 0, url))

    if candidates:
        return max(candidates, key=lambda item: item[0])[1]

    img = card.select_one("img[src]")
    return img.get("src") if img else None


def scrape_matches(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    results = []
    seen = set()

    for badge in soup.select('[data-testid="metadata-badge"][aria-label="UPCOMING"]'):
        card = badge.find_parent("article")
        if not card:
            continue

        link = card.select_one('a[href*="/detail/"]')
        if not link:
            continue

        title_node = card.select_one("p span") or link
        title = " ".join(title_node.get_text(" ", strip=True).split())
        href = link.get("href", "")
        id_match = re.search(r"/detail/([^/?]+)", href)
        image_url = pick_jpeg(card)

        if not title or not id_match or not image_url:
            continue

        match_id = id_match.group(1)
        if match_id in seen:
            continue
        seen.add(match_id)

        time_node = card.select_one("p.qKxeGx")
        live_text = " ".join(time_node.get_text(" ", strip=True).split()) if time_node else None

        results.append({
            "id": match_id,
            "title": title,
            "status": "UPCOMING",
            "schedule_text": live_text,
            "match_url": urljoin(PAGE_URL, href),
            "thumbnail_url": urljoin(PAGE_URL, image_url),
        })

    return results


def download_image(session: requests.Session, match: dict) -> str | None:
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{match['id']}.jpg"
    destination = IMAGE_DIR / filename

    # Refresh the local image each run so a changed poster for the same match is updated.
    response = session.get(match["thumbnail_url"], timeout=40)
    response.raise_for_status()
    content_type = response.headers.get("Content-Type", "").lower()
    if not content_type.startswith("image/"):
        raise ValueError(f"Thumbnail URL did not return an image: {content_type}")

    destination.write_bytes(response.content)
    return destination.as_posix()


def main() -> None:
    with requests.Session() as session:
        session.headers.update(HEADERS)
        response = session.get(PAGE_URL, timeout=45)
        response.raise_for_status()

        matches = scrape_matches(response.text)
        if not matches:
            raise RuntimeError(
                "No UPCOMING cards were found. Prime Video may have changed "
                "its page markup or blocked this request; check the Actions log."
            )

        for item in matches:
            try:
                item["local_thumbnail"] = download_image(session, item)
            except Exception as exc:
                logging.warning("Image download failed for %s: %s", item["title"], exc)
                item["local_thumbnail"] = None

    payload = {
        "source": PAGE_URL,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "count": len(matches),
        "matches": matches,
    }
    OUT_JSON.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\\n",
        encoding="utf-8",
    )
    logging.info("Wrote %d upcoming matches to %s", len(matches), OUT_JSON)


if __name__ == "__main__":
    main()
