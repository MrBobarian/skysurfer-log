"""Build the SkySurfer email body from a published devlog post."""

from dataclasses import dataclass, field
from datetime import date
from html import escape
from html.parser import HTMLParser
from pathlib import PurePosixPath
from urllib.parse import quote, urljoin, urlsplit


RASTER_FORMATS = {".png", ".jpg", ".jpeg", ".gif"}
VIDEO_FORMATS = {".mp4", ".webm", ".ogv", ".mov"}
VIDEO_HOSTS = {"youtube.com", "www.youtube.com", "www.youtube-nocookie.com",
               "youtu.be", "vimeo.com", "player.vimeo.com"}


def public_url(base, value):
    if not value:
        return ""
    url = urljoin(base, value)
    parsed = urlsplit(url)
    if parsed.scheme == "https" and parsed.hostname and parsed.username is None:
        return url
    return ""


def file_format(url):
    return PurePosixPath(urlsplit(url).path).suffix.lower()


@dataclass
class Media:
    target: str
    image: str = ""
    alt: str = ""
    video: bool = False
    caption: list[str] = field(default_factory=list)


class PostMedia(HTMLParser):
    def __init__(self, post_url):
        super().__init__()
        self.post_url = post_url
        self.items = []
        self.in_main = False
        self.in_video = False
        self.in_caption = False
        self.caption = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "main":
            self.in_main = True
        if not self.in_main:
            return
        if tag == "figure":
            self.caption = []
        if tag == "figcaption":
            self.in_caption = True

        source = public_url(self.post_url, attrs.get("src") or attrs.get("data-src"))
        if tag == "img" and not self.in_video and file_format(source) in RASTER_FORMATS:
            self.add(Media(self.post_url, source, attrs.get("alt") or "Image from the devlog"))
        if tag == "video":
            self.in_video = True
            poster = public_url(self.post_url, attrs.get("poster"))
            anchor = attrs.get("id")
            target = f"{self.post_url}#{quote(anchor)}" if anchor else self.post_url
            image = poster if file_format(poster) in RASTER_FORMATS else ""
            self.add(Media(target, image, "Video thumbnail", video=True))
        if tag in {"iframe", "a"}:
            target = source if tag == "iframe" else public_url(self.post_url, attrs.get("href"))
            if file_format(target) in VIDEO_FORMATS or urlsplit(target).hostname in VIDEO_HOSTS:
                self.add(Media(target, video=True))

    def handle_endtag(self, tag):
        if tag == "main":
            self.in_main = False
        if tag == "video":
            self.in_video = False
        if tag == "figcaption":
            self.in_caption = False
        if tag == "figure":
            self.caption = None

    def handle_data(self, text):
        if self.in_caption and self.caption is not None:
            self.caption.append(text)

    def add(self, media):
        if self.caption is not None:
            media.caption = self.caption
        self.items.append(media)


def button(label, url):
    return (
        f'<a href="{escape(url)}" style="display:inline-block;padding:12px 18px;'
        f'background-color:#acdfff;color:#171c3d;text-decoration:none;font-weight:bold;">'
        f'{escape(label)}</a>'
    )


def render_media(item):
    contents = []
    if item.image:
        contents.append(
            f'<a href="{escape(item.target)}"><img src="{escape(item.image)}" alt="{escape(item.alt)}" '
            'width="572" style="display:block;width:100%;height:auto;border:0;"></a>'
        )
    if item.video:
        contents.append(f'<div style="margin-top:10px;">{button("Watch video", item.target)}</div>')
    caption = " ".join("".join(item.caption).split())
    if caption:
        contents.append(
            f'<p style="margin:9px 0 0;color:#ccd4f3;font-size:13px;line-height:1.5;">'
            f'{escape(caption)}</p>'
        )
    return f'<div style="margin:0 0 22px;">{"".join(contents)}</div>'


def render_email(entry, summary, post_html):
    url = entry["url"]
    parser = PostMedia(url)
    parser.feed(post_html)
    parser.close()
    selected = []
    seen = set()
    counts = {False: 0, True: 0}
    for item in parser.items:
        identity = (item.target, item.image, item.video)
        if identity in seen or counts[item.video] >= (2 if item.video else 3):
            continue
        seen.add(identity)
        counts[item.video] += 1
        selected.append(render_media(item))

    header = escape(urljoin(url, "../media/newsletter-header.jpg"))
    grid = escape(urljoin(url, "../media/newsletter-grid.png"))
    post_date = date.fromisoformat(entry["date"]).strftime("%d %b %Y")
    return f'''<!-- buttondown-editor-mode: plaintext -->
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="width:100%;border-collapse:collapse;background-color:#38275f;">
<tr><td bgcolor="#38275f" style="padding:4px;background-color:#38275f;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="width:100%;border-collapse:collapse;background-color:#191d3e;color:#ffffff;">
<tr><td bgcolor="#191d3e">
<img src="{header}" alt="SkySurfer Transmission Archive. Upload Computer." width="592" style="display:block;width:100%;height:auto;border:0;color:#dfcdfd;font-family:Arial,sans-serif;font-size:24px;">
</td></tr>
<tr><td bgcolor="#191d3e" background="{grid}" style="background-color:#191d3e;background-image:url('{grid}');padding:18px 10px;color:#ffffff;font-family:Arial,sans-serif;">
<p style="margin:0 0 10px;color:#acdfff;font-family:Consolas,monospace;font-size:12px;letter-spacing:1.5px;">DEVLOG / {post_date.upper()}</p>
<h2 style="margin:0 0 12px;color:#ffffff;font-size:28px;line-height:1.15;">{escape(entry["title"])}</h2>
<p style="margin:0 0 24px;color:#e7ebff;font-size:16px;line-height:1.6;">{escape(summary)}</p>
{"".join(selected)}
<p style="margin:0;">{button("Read the full devlog", url)}</p>
</td></tr>
</table>
</td></tr>
</table>'''
