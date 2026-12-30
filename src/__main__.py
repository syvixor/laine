import os
import io
import sys
import time
import json
import html
import shutil
import zipfile
import tempfile
import threading
import requests
import questionary
from PIL import Image
from tqdm import tqdm
from bs4 import BeautifulSoup
from prompt_toolkit import Application
from prompt_toolkit.application.current import get_app
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.keys import Keys
from prompt_toolkit.layout import FormattedTextControl, Layout, Window
from prompt_toolkit.styles import Style

try:
    from . import __version__
except ImportError:
    __version__ = "0.2.0"

PROVIDERS = {
    "Comic Action": {
        "base_url": "https://comic-action.com/episode/",
        "referer": "https://comic-action.com"
    },
    "Comic Border": {
        "base_url": "https://comicborder.com/episode/",
        "referer": "https://comicborder.com"
    },
    "Comic Days": {
        "base_url": "https://comic-days.com/episode/",
        "referer": "https://comic-days.com"
    },
    "Comic Gardo": {
        "base_url": "https://comic-gardo.com/episode/",
        "referer": "https://comic-gardo.com"
    },
    "Comic Trail": {
        "base_url": "https://comic-trail.com/episode/",
        "referer": "https://comic-trail.com"
    },
    "Comic Zenon": {
        "base_url": "https://comic-zenon.com/episode/",
        "referer": "https://comic-zenon.com"
    },
    "Flat Hero's": {
        "base_url": "https://viewer.heros-web.com/episode/",
        "referer": "https://viewer.heros-web.com"
    },
    "Ichicomi": {
        "base_url": "https://ichicomi.com/episode/",
        "referer": "https://ichicomi.com"
    },
    "Kuragebunch": {
        "base_url": "https://kuragebunch.com/episode/",
        "referer": "https://kuragebunch.com"
    },
    "Magcomi": {
        "base_url": "https://magcomi.com/episode/",
        "referer": "https://magcomi.com"
    },
    "Shonen Jump+": {
        "base_url": "https://shonenjumpplus.com/episode/",
        "referer": "https://shonenjumpplus.com"
    },
    "Sunday Webry": {
        "base_url": "https://www.sunday-webry.com/episode/",
        "referer": "https://www.sunday-webry.com"
    },
    "Tonarinoyj": {
        "base_url": "https://tonarinoyj.jp/episode/",
        "referer": "https://tonarinoyj.jp"
    }
}

# ╔══════════════════════════════════════════════════════════════╗
# ║                         COOKIE CLASS                         ║
# ╚══════════════════════════════════════════════════════════════╝

class Cookie:
    # Represents a single browser cookie entry
    # Allows converting it back into a dict usable by requests
    def __init__(self, domain, expirationDate, hostOnly, httpOnly, name, path,
                 sameSite, secure, session, storeId, value):
        self.domain = domain
        self.expirationDate = expirationDate
        self.hostOnly = hostOnly
        self.httpOnly = httpOnly
        self.name = name
        self.path = path
        self.sameSite = sameSite
        self.secure = secure
        self.session = session
        self.storeId = storeId
        self.value = value

    def to_dict(self):
        return {
            "domain": self.domain,
            "expirationDate": self.expirationDate,
            "hostOnly": self.hostOnly,
            "httpOnly": self.httpOnly,
            "name": self.name,
            "path": self.path,
            "sameSite": self.sameSite,
            "secure": self.secure,
            "session": self.session,
            "storeId": self.storeId,
            "value": self.value,
        }

# ╔══════════════════════════════════════════════════════════════╗
# ║                  COOKIE LOADING / HANDLING                   ║
# ╚══════════════════════════════════════════════════════════════╝

def load_cookies_from_file(filename="cookie.json", verbose=True):
    cookies = []
    if verbose:
        print("✦ Loading Cookies...")
    if not os.path.exists(filename):
        if verbose:
            print(f"✗ Unable to locate '{filename}' file. Skipping authentication...")
        return cookies
    try:
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
            for item in data:
                cookies.append(
                    Cookie(
                        domain=item.get("domain"),
                        expirationDate=item.get("expirationDate"),
                        hostOnly=item.get("hostOnly"),
                        httpOnly=item.get("httpOnly"),
                        name=item.get("name"),
                        path=item.get("path"),
                        sameSite=item.get("sameSite"),
                        secure=item.get("secure"),
                        session=item.get("session"),
                        storeId=item.get("storeId"),
                        value=item.get("value"),
                    )
                )
        if verbose:
            print("✓ Cookie file located and processed.")
    except json.JSONDecodeError as e:
        if verbose:
            print(f"✗ Error: an error occurred while decoding cookie file: {e}. Skipping...")
    except Exception as e:
        if verbose:
            print(f"✗ Error: An error occurred while loading cookies: {e}. Skipping...")
    return cookies

# ╔══════════════════════════════════════════════════════════════╗
# ║                    NETWORK FETCH HELPERS                     ║
# ╚══════════════════════════════════════════════════════════════╝

def fetch_with_retries(url, cookies=None, referer=None):
    max_retries = 5
    for i in range(max_retries):
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                "Referer": referer
            }
            req_cookies = {}
            if cookies:
                for cookie in cookies:
                    req_cookies[cookie.name] = cookie.value
            resp = requests.get(
                url, headers=headers, cookies=req_cookies, timeout=15
            )
            resp.raise_for_status()
            return resp
        except Exception as e:
            if i < max_retries - 1:
                time.sleep(2 * (2 ** i))
            else:
                raise e

def extract_chapter_json(page_url, cookies=None, referer=None):
    resp = fetch_with_retries(page_url, cookies=cookies, referer=referer)
    soup = BeautifulSoup(resp.text, "lxml")
    json_data = soup.find(id="episode-json")
    if not json_data or not json_data.has_attr("data-value"):
        raise ValueError("Data couldn't be found!")
    unescaped = html.unescape(json_data["data-value"])
    return json.loads(unescaped)

def parse_pages(json_blob):
    pages = json_blob["readableProduct"]["pageStructure"]["pages"]
    parsed = []
    for page in pages:
        src = page.get("src")
        width = int(page.get("width", 0))
        height = int(page.get("height", 0))
        if src and width and height:
            parsed.append({
                "src": src,
                "width": width,
                "height": height
            })
    parsed.sort(key=lambda p: p["src"])
    return parsed

# ╔══════════════════════════════════════════════════════════════╗
# ║                    IMAGE FIXING / PATCHING                   ║
# ╚══════════════════════════════════════════════════════════════╝

def detect_transparent_strip(img):
    width, height = img.size
    max_transparent_width = 0
    for x in reversed(range(width)):
        if all(img.getpixel((x, y))[3] == 0 for y in range(height)):
            max_transparent_width += 1
        else:
            break
    return max_transparent_width


def deobfuscate(img, width, height):
    spacing_w, spacing_h = (width // 32) * 8, (height // 32) * 8
    dst = Image.new("RGBA", (width, height))

    for x in range(0, width - spacing_w + 1, spacing_w):
        for y_offset in range(0, height - spacing_h + 1, spacing_h):
            initial_y_start = (x // spacing_w) * spacing_h + spacing_h
            for y in range(initial_y_start, height - spacing_h + 1, spacing_h):
                old_rect = (x, y, x + spacing_w, y + spacing_h)
                new_x = (y // spacing_h) * spacing_w
                new_y = (x // spacing_w) * spacing_h
                new_rect = (new_x, new_y, new_x + spacing_w, new_y + spacing_h)
                dst.paste(img.crop(new_rect), old_rect[:2])
                dst.paste(img.crop(old_rect), new_rect[:2])

    for i in range(4):
        mx, my = i * spacing_w, i * spacing_h
        if mx + spacing_w <= width and my + spacing_h <= height:
            mid_rect = (mx, my, mx + spacing_w, my + spacing_h)
            dst.paste(img.crop(mid_rect), mid_rect[:2])

    if width % spacing_w:
        box = (width - (width % spacing_w), 0, width, height)
        dst.paste(img.crop(box), (width - (width % spacing_w), 0))

    if height % spacing_h:
        box = (0, height - (height % spacing_h), width, height)
        dst.paste(img.crop(box), (0, height - (height % spacing_h)))

    return dst


def restore_right_strip(deob_img, orig_img, width, height, strip_width):
    if strip_width > 0:
        box = (width - strip_width, 0, width, height)
        strip = orig_img.crop(box)
        deob_img.paste(strip, (width - strip_width, 0))

def process_page(page, index, output_dir, cookies=None, referer=None):
    img_resp = fetch_with_retries(page["src"], cookies=cookies, referer=referer)
    with Image.open(io.BytesIO(img_resp.content)) as raw_img:
        orig_img = raw_img.convert("RGBA")
    deob = deobfuscate(orig_img, page["width"], page["height"])
    strip_width = detect_transparent_strip(deob)
    restore_right_strip(deob, orig_img, page["width"], page["height"], strip_width)
    file_path = os.path.join(output_dir, f"{index:03d}.png")
    deob.save(file_path)

# ╔══════════════════════════════════════════════════════════════╗
# ║                     CHAPTER PROCESSING                       ║
# ╚══════════════════════════════════════════════════════════════╝

def download_chapter(chapter_id, output_path, cookies=None, base_url=None, referer=None, progress_callback=None):
    chapter_url = f"{base_url}{chapter_id}"
    with tempfile.TemporaryDirectory() as temp_dir:
        if progress_callback is not None:
            progress_callback("fetching", 0, 0)
        else:
            print("✦ Fetching...")
        json_blob = extract_chapter_json(chapter_url, cookies=cookies, referer=referer)
        pages = parse_pages(json_blob)
        total_pages = len(pages)
        if progress_callback is not None:
            progress_callback("processing", 0, total_pages)
            for i, page in enumerate(pages, 1):
                process_page(page, i, temp_dir, cookies=cookies, referer=referer)
                progress_callback("processing", i, total_pages)
            progress_callback("zipping", total_pages, total_pages)
        else:
            print(f"✦ Processing {len(pages)} Pages...")
            for i, page in enumerate(tqdm(pages, desc="✦ Processing", bar_format="{l_bar}{bar} {n_fmt}/{total_fmt}"), 1):
                process_page(page, i, temp_dir, cookies=cookies, referer=referer)
        zip_filename = os.path.abspath(output_path or f"{chapter_id}.zip")
        with zipfile.ZipFile(zip_filename, "w") as zipf:
            for img_file in sorted(os.listdir(temp_dir)):
                if img_file.endswith(".png"):
                    zipf.write(os.path.join(temp_dir, img_file), arcname=img_file)
        if progress_callback is not None:
            progress_callback("done", total_pages, total_pages)
        else:
            print("✓ Deobfuscated & Downloaded")

# ╔══════════════════════════════════════════════════════════════╗
# ║                            MAIN                              ║
# ╚══════════════════════════════════════════════════════════════╝

TUI_STYLE = Style.from_dict({
    "title": "bold #7dd3fc",
    "separator": "#4b5563",
    "heading": "bold #a5b4fc",
    "provider": "#d1d5db",
    "selected": "bold reverse #ffffff",
    "selected-blur": "bold #facc15",
    "focused": "bold #facc15",
    "muted": "#9ca3af",
    "value": "#e5e7eb",
    "label": "bold #e5e7eb",
    "input": "bold #facc15",
    "input-border": "#6b7280",
    "hint": "#9ca3af",
    "success": "bold #4ade80",
    "error": "bold #f87171",
    "progress": "#38bdf8",
})

def _truncate(text, width):
    if width <= 0:
        return ""
    if len(text) <= width:
        return text
    if width == 1:
        return "…"
    return text[:width - 1] + "…"

def run_legacy():
    print("✦ Multi-Site Manga Chapter Downloader ✦")
    while True:
        choice = questionary.select(
            "Select Provider:",
            choices=list(PROVIDERS.keys())
        ).ask()

        if not choice:
            print("✗ No provider selected. Exiting...")
            return

        provider = PROVIDERS[choice]
        cookies = load_cookies_from_file()
        chapter_id = input("➤ Chapter ID: ").strip()
        try:
            download_chapter(
                chapter_id,
                f"{chapter_id}.zip",
                cookies=cookies,
                base_url=provider["base_url"],
                referer=provider["referer"]
            )
        except Exception as e:
            print(f"✗ Error: {e}")
        if not questionary.confirm("Go again?", default=True).ask():
            break

def run_tui():
    provider_names = list(PROVIDERS.keys())
    cookie_exists = os.path.exists("cookie.json")
    cookies = load_cookies_from_file("cookie.json", verbose=False)
    if cookies:
        cookie_status = f"{len(cookies)} loaded"
        cookie_style = "class:success"
    elif cookie_exists:
        cookie_status = "none loaded"
        cookie_style = "class:muted"
    else:
        cookie_status = "not found (skipped)"
        cookie_style = "class:muted"

    state = {
        "mode": "setup",
        "provider_index": 0,
        "focus": "providers",
        "chapter_id": "",
        "form_error": "",
        "stage": "",
        "current": 0,
        "total": 0,
        "error": "",
        "output_path": "",
        "restart_choice": 0,
    }
    spinner_frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]

    def get_terminal_width():
        try:
            columns = get_app().output.get_size().columns
        except Exception:
            columns = shutil.get_terminal_size((80, 24)).columns
        return max(20, columns - 1)

    def render():
        content_width = get_terminal_width()
        out = []

        def add_parts(parts, max_width=None):
            remaining = content_width if max_width is None else max_width
            for style, text in parts:
                if remaining <= 0:
                    break
                text = _truncate(text, remaining)
                if text:
                    out.append((style, text))
                    remaining -= len(text)
            out.append(("", "\n"))

        def add_line(style, text=""):
            add_parts([(style, text)])

        add_line("class:title", f" ✦ Laine v{__version__} — Multi-Site Manga Chapter Downloader")
        add_line("class:separator", "─" * content_width)

        columns = 2 if content_width >= 62 else 1
        rows = (len(provider_names) + columns - 1) // columns
        gap = 2
        cell_width = max(1, (content_width - gap * (columns - 1)) // columns)

        left_header = " Providers (↑/↓ or j/k)"
        right_header = f"Cookies: {cookie_status} "
        padding = max(1, content_width - len(left_header) - len(right_header))
        add_parts([
            ("class:heading", left_header),
            ("", " " * padding),
            (cookie_style, right_header),
        ])

        for row in range(rows):
            parts = []
            for col in range(columns):
                idx = col * rows + row
                if idx >= len(provider_names):
                    parts.append(("class:provider", " " * cell_width))
                else:
                    name = provider_names[idx]
                    selected = idx == state["provider_index"]
                    prefix = "▸ " if selected else "  "
                    text = _truncate(prefix + name, cell_width - 1)
                    text = text + " " * (cell_width - len(text))
                    if selected:
                        style = (
                            "class:selected"
                            if state["focus"] == "providers" and state["mode"] == "setup"
                            else "class:selected-blur"
                        )
                    else:
                        style = "class:provider"
                    parts.append((style, text))
                if col < columns - 1:
                    parts.append(("", " " * gap))
            add_parts(parts)

        provider_name = provider_names[state["provider_index"]]
        provider = PROVIDERS[provider_name]
        add_parts([
            ("class:muted", " Selected: "),
            ("class:value", provider_name),
            ("class:muted", f" · {provider['base_url']}"),
        ])
        add_line("class:separator", "─" * content_width)

        chapter_id = state["chapter_id"]
        if state["focus"] == "chapter" and state["mode"] == "setup":
            input_value = chapter_id + "█" if chapter_id else "█"
            input_style = "class:input"
        else:
            input_value = chapter_id if chapter_id else "(not set)"
            input_style = "class:value" if chapter_id else "class:muted"
        add_parts([
            ("class:label", " Chapter ID: "),
            ("class:input-border", "["),
            (input_style, input_value),
            ("class:input-border", "]"),
            ("class:muted", "   Tab: switch focus"),
        ])

        if chapter_id.strip():
            output_preview = os.path.abspath(f"{chapter_id.strip()}.zip")
            output_style = "class:value"
        else:
            output_preview = "(output: <chapter_id>.zip)"
            output_style = "class:muted"
        add_parts([
            ("class:label", " Output:     "),
            (output_style, output_preview),
        ])
        add_line("class:separator", "─" * content_width)

        if state["mode"] == "setup":
            if state["form_error"]:
                add_parts([
                    ("class:label", " Status: "),
                    ("class:error", f"✗ {state['form_error']}"),
                ])
            else:
                add_parts([
                    ("class:label", " Status: "),
                    ("class:value", "Ready — select a provider, enter a chapter ID, then press Enter."),
                ])
            add_line("class:hint", " Tip: Enter in the provider list moves to the Chapter ID field.")
        elif state["mode"] == "downloading":
            frame = spinner_frames[int(time.monotonic() * 10) % len(spinner_frames)]
            stage = state["stage"]
            if stage == "fetching":
                add_parts([
                    ("class:label", " Status: "),
                    ("class:progress", f"{frame} Fetching chapter metadata..."),
                ])
                add_line("class:muted", " Waiting for the chapter page...")
            elif stage == "processing":
                total = max(1, state["total"])
                current = state["current"]
                percent = min(100, int(current * 100 / total))
                add_parts([
                    ("class:label", " Status: "),
                    ("class:progress", f"{frame} Downloading & deobfuscating page {current}/{total}..."),
                ])
                bar_width = max(10, min(40, content_width - 12))
                filled = int(bar_width * current / total)
                bar = "█" * filled + "░" * (bar_width - filled)
                add_parts([
                    ("", " "),
                    ("class:progress", bar),
                    ("class:value", f" {percent}%"),
                ])
            elif stage == "zipping":
                add_parts([
                    ("class:label", " Status: "),
                    ("class:progress", f"{frame} Packing ZIP archive..."),
                ])
                add_parts([
                    ("", " "),
                    ("class:success", "ZIP archive ready"),
                ])
            else:
                add_parts([
                    ("class:label", " Status: "),
                    ("class:progress", f"{frame} Working..."),
                ])
                add_line("")
        elif state["mode"] == "done":
            add_parts([
                ("class:label", " Status: "),
                ("class:success", "✓ Deobfuscated & Downloaded"),
            ])
            add_parts([
                ("class:label", " Saved:  "),
                ("class:value", state["output_path"] or "(unknown)"),
            ])
            go_again = state["restart_choice"] == 0
            add_parts([
                ("class:label", " Go again?  "),
                ("class:selected" if go_again else "class:provider", " Yes "),
                ("", "   "),
                ("class:selected" if not go_again else "class:provider", " No "),
            ])
        else:
            add_parts([
                ("class:label", " Status: "),
                ("class:error", "✗ Error"),
            ])
            add_line("class:error", f"  {state['error'] or 'Unknown error'}")

        add_line("class:separator", "─" * content_width)
        if state["mode"] == "setup":
            footer = " ↑/↓ select provider · Tab switch focus · Enter confirm/start · Esc/Ctrl+C quit"
        elif state["mode"] == "downloading":
            footer = " Downloading in progress... · Ctrl+C quit"
        elif state["mode"] == "done":
            footer = " ←/→ or h/l choose Yes/No · Enter confirm · Esc exit"
        else:
            footer = " Enter/Esc back to setup · Ctrl+C quit"
        add_line("class:hint", footer)
        return out

    kb = KeyBindings()

    def move_provider(delta, event):
        state["provider_index"] = (state["provider_index"] + delta) % len(provider_names)
        state["form_error"] = ""
        event.app.invalidate()

    def start_download(event):
        provider_name = provider_names[state["provider_index"]]
        provider = PROVIDERS[provider_name]
        chapter_id = state["chapter_id"]
        state["mode"] = "downloading"
        state["stage"] = "fetching"
        state["current"] = 0
        state["total"] = 0
        state["error"] = ""
        state["form_error"] = ""
        event.app.invalidate()

        def on_progress(stage, current, total):
            state["stage"] = stage
            state["current"] = current
            state["total"] = total
            app.invalidate()

        def worker():
            try:
                download_chapter(
                    chapter_id,
                    f"{chapter_id}.zip",
                    cookies=cookies,
                    base_url=provider["base_url"],
                    referer=provider["referer"],
                    progress_callback=on_progress
                )
                state["output_path"] = os.path.abspath(f"{chapter_id}.zip")
                state["mode"] = "done"
                state["stage"] = "done"
            except Exception as e:
                state["mode"] = "error"
                state["error"] = str(e)
            finally:
                app.invalidate()

        threading.Thread(target=worker, daemon=True).start()

    @kb.add("up")
    def _(event):
        if state["mode"] == "setup" and state["focus"] == "providers":
            move_provider(-1, event)
        elif state["mode"] == "done":
            state["restart_choice"] = (state["restart_choice"] - 1) % 2
            event.app.invalidate()

    @kb.add("down")
    def _(event):
        if state["mode"] == "setup" and state["focus"] == "providers":
            move_provider(1, event)
        elif state["mode"] == "done":
            state["restart_choice"] = (state["restart_choice"] + 1) % 2
            event.app.invalidate()

    @kb.add("left")
    @kb.add("right")
    def _(event):
        if state["mode"] == "done":
            state["restart_choice"] = (state["restart_choice"] + 1) % 2
            event.app.invalidate()

    @kb.add("tab")
    @kb.add("s-tab")
    def _(event):
        if state["mode"] == "setup":
            state["focus"] = "chapter" if state["focus"] == "providers" else "providers"
            state["form_error"] = ""
            event.app.invalidate()

    @kb.add("backspace")
    def _(event):
        if state["mode"] == "setup" and state["focus"] == "chapter":
            state["chapter_id"] = state["chapter_id"][:-1]
            state["form_error"] = ""
            event.app.invalidate()

    @kb.add("enter")
    def _(event):
        if state["mode"] == "setup":
            if state["focus"] == "providers":
                state["focus"] = "chapter"
                event.app.invalidate()
                return
            chapter_id = state["chapter_id"].strip()
            if not chapter_id:
                state["form_error"] = "Chapter ID cannot be empty."
                event.app.invalidate()
                return
            state["chapter_id"] = chapter_id
            start_download(event)
        elif state["mode"] == "done":
            if state["restart_choice"] == 0:
                state["mode"] = "setup"
                state["provider_index"] = 0
                state["focus"] = "providers"
                state["chapter_id"] = ""
                state["form_error"] = ""
                state["stage"] = ""
                state["current"] = 0
                state["total"] = 0
                state["error"] = ""
                state["output_path"] = ""
                state["restart_choice"] = 0
                event.app.invalidate()
            else:
                event.app.exit(result=state)
        else:
            state["mode"] = "setup"
            state["error"] = ""
            state["form_error"] = ""
            state["stage"] = ""
            state["current"] = 0
            state["total"] = 0
            state["focus"] = "chapter"
            state["restart_choice"] = 0
            event.app.invalidate()

    @kb.add("escape")
    def _(event):
        if state["mode"] == "error":
            state["mode"] = "setup"
            state["error"] = ""
            state["form_error"] = ""
            state["stage"] = ""
            state["current"] = 0
            state["total"] = 0
            state["focus"] = "chapter"
            event.app.invalidate()
        elif state["mode"] == "done":
            event.app.exit(result=state)
        elif state["mode"] == "setup":
            if state["focus"] == "chapter":
                state["focus"] = "providers"
                state["form_error"] = ""
                event.app.invalidate()
            else:
                event.app.exit(result=state)

    @kb.add("c-c")
    @kb.add("c-q")
    def _(event):
        event.app.exit(result=state)

    @kb.add(Keys.Any)
    def _(event):
        if state["mode"] != "setup":
            if state["mode"] == "done":
                data = event.data
                if data in ("j", "l"):
                    state["restart_choice"] = 1
                    event.app.invalidate()
                elif data in ("h", "k"):
                    state["restart_choice"] = 0
                    event.app.invalidate()
            return
        data = event.data
        if not data:
            return
        if state["focus"] == "providers":
            if data == "j":
                move_provider(1, event)
            elif data == "k":
                move_provider(-1, event)
            return
        if state["focus"] == "chapter" and data.isprintable():
            state["chapter_id"] += data
            state["form_error"] = ""
            event.app.invalidate()

    app = Application(
        layout=Layout(Window(
            content=FormattedTextControl(render),
            always_hide_cursor=True,
        )),
        key_bindings=kb,
        style=TUI_STYLE,
        full_screen=True,
        mouse_support=False,
        refresh_interval=0.2,
    )
    return app.run()

def main():
    if sys.stdin.isatty() and sys.stdout.isatty():
        result = run_tui()
        if result:
            if result.get("mode") == "done":
                print("✓ Deobfuscated & Downloaded")
            elif result.get("mode") == "error":
                print(f"✗ Error: {result.get('error')}")
        return
    run_legacy()

if __name__ == "__main__":
    main()