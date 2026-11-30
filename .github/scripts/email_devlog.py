"""Send one Buttondown email per newly published SkySurfer entry."""

import json
import os
import subprocess
import time
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from devlog_email_layout import render_email


FEED_URL = "https://mrbobarian.github.io/skysurfer-log/feed.xml"
BUTTONDOWN_URL = "https://api.buttondown.com/v1/emails"
ATOM = {"atom": "http://www.w3.org/2005/Atom"}


def feed_entries(data):
    return {
        entry.findtext("atom:id", namespaces=ATOM): entry
        for entry in ET.fromstring(data).findall("atom:entry", ATOM)
    }


def new_entries(before_sha):
    previous = json.loads(subprocess.check_output(
        ["git", "show", f"{before_sha}:entries.json"], text=True
    ))
    previous_ids = {entry["id"] for entry in previous}
    current = json.loads(Path("entries.json").read_text(encoding="utf-8"))
    return [entry for entry in reversed(current) if entry["id"] not in previous_ids]


def wait_for_public_feed(urls):
    deadline = time.monotonic() + 540
    while True:
        try:
            request = Request(FEED_URL, headers={"Cache-Control": "no-cache"})
            with urlopen(request, timeout=15) as response:
                if urls <= feed_entries(response.read()).keys():
                    return
        except (URLError, TimeoutError, ET.ParseError):
            pass
        if time.monotonic() >= deadline:
            raise SystemExit("Timed out waiting for GitHub Pages to publish the new entries. Rerun this job after deployment.")
        time.sleep(15)


def send_email(entry, summary, api_key):
    url = entry["url"]
    with urlopen(url, timeout=30) as response:
        post_html = response.read().decode("utf-8")
    body = render_email(entry, summary, post_html)
    request = Request(
        BUTTONDOWN_URL,
        data=json.dumps({
            "subject": f"SkySurfer devlog · {entry['title']}",
            "slug": f"skysurfer-{entry['id']}",
            "body": body,
            "status": "about_to_send",
        }).encode("utf-8"),
        headers={
            "Authorization": f"Token {api_key}",
            "Content-Type": "application/json",
            "X-Buttondown-Live-Dangerously": "true",
            "X-Idempotency-Key": str(uuid.uuid5(uuid.NAMESPACE_URL, url)),
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=30) as response:
            result = json.load(response)
    except HTTPError as error:
        try:
            code = json.load(error).get("code", "unknown")
        except (ValueError, AttributeError):
            code = "unknown"
        raise SystemExit(f"Buttondown rejected {entry['id']} (HTTP {error.code}, {code}).") from None
    print(f"{entry['id']}: Buttondown email {result['id']} ({result['status']}).")


def main():
    entries = new_entries(os.environ["BEFORE_SHA"])
    if not entries:
        print("No new devlog entries.")
        return

    api_key = os.environ.get("BUTTONDOWN_API_KEY")
    if not api_key:
        raise SystemExit("Add the BUTTONDOWN_API_KEY repository secret before sending.")

    feed = feed_entries(Path("feed.xml").read_bytes())
    emails = []
    for entry in entries:
        url = entry["url"]
        parsed_url = urlsplit(url)
        if (
            parsed_url.scheme != "https"
            or parsed_url.netloc != "mrbobarian.github.io"
            or parsed_url.path != f"/skysurfer-log/posts/{entry['id']}.html"
            or url not in feed
        ):
            raise SystemExit(f"New entry {entry['id']} is missing a matching public post in feed.xml.")
        summary = feed[url].findtext("atom:summary", namespaces=ATOM)
        if not summary or not summary.strip():
            raise SystemExit(f"New entry {entry['id']} is missing its summary in feed.xml.")
        emails.append((entry, summary.strip()))

    wait_for_public_feed({entry["url"] for entry in entries})
    for entry, summary in emails:
        send_email(entry, summary, api_key)


if __name__ == "__main__":
    main()
