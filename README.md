## 🌊 Laine

command-line tool to deobfuscate & download manga chapters from multiple official Japanese providers.

### 🪐 Features

- Full-screen TUI with provider selection, chapter input, and live progress.
- Supports multiple official japanese providers.
- Deobfuscates scrambled image blocks.
- Saves chapter as PNG images inside a ZIP archive.

### 🧩 Requirements

- Python `3.11` or higher
- [uv](https://docs.astral.sh/uv/)

Dependencies are automatically installed with `uv`:

- `requests`
- `beautifulsoup4`
- `pillow`
- `tqdm`
- `lxml`
- `questionary`
- `prompt_toolkit`

### 🚀 Installation

Install with uv:

```bash
uv tool install laine
```

Or install from a local clone:

```bash
git clone https://github.com/syvixor/laine.git
cd laine
uv sync
uv run laine
```

> 🔒 Make sure you have Python 3.11+ and uv installed.

### 💎 Providers

| Provider           | Base URL                                     | Auth Support (Cookies) | Tested |
|--------------------|----------------------------------------------|------------------------|--------|
| **Comic Action**   | [Visit](https://comic-action.com)            | ✅ Supported           | ✅ Yes |
| **Comic Border**   | [Visit](https://comicborder.com)             | ⚠️ Unavailable         | ✅ Yes |
| **Comic Days**     | [Visit](https://comic-days.com)              | ✅ Supported           | ✅ Yes |
| **Comic Gardo**    | [Visit](https://comic-gardo.com)             | ✅ Supported           | ✅ Yes |
| **Comic Trail**    | [Visit](https://comic-trail.com)             | ⚠️ Unavailable         | ✅ Yes |
| **Comic Zenon**    | [Visit](https://comic-zenon.com)             | ✅ Supported           | ✅ Yes |
| **Flat Hero's**    | [Visit](https://viewer.heros-web.com)        | ✅ Supported           | ✅ Yes |
| **Ichicomi**       | [Visit](https://ichicomi.com)                | ✅ Supported           | ✅ Yes |
| **Kuragebunch**    | [Visit](https://kuragebunch.com)             | ✅ Supported           | ✅ Yes |
| **Magcomi**        | [Visit](https://magcomi.com)                 | ✅ Supported           | ✅ Yes |
| **Shonen Jump+**   | [Visit](https://shonenjumpplus.com)          | ✅ Supported           | ✅ Yes |
| **Sunday Webry**   | [Visit](https://www.sunday-webry.com)        | ⚠️ Unavailable         | ✅ Yes |
| **Tonarinoyj**     | [Visit](https://tonarinoyj.jp)               | ⚠️ Unavailable         | ✅ Yes |


### ✨ Usage

Once installed, run the command:

```bash
laine
```

- You’ll see the full-screen TUI with a list of providers.
- Use the arrow keys (or `j`/`k`) to select a provider.
- Press `Tab` to switch to the Chapter ID field and enter the ID.
- Press `Enter` to start the download and watch live progress.
- After completion, choose **Yes** to download another chapter from the beginning or **No** to exit.
- The result will be a ZIP archive containing clean, deobfuscated PNG images of the manga chapter.

### ⌨️ TUI Controls

| Key | Action |
|-----|--------|
| `↑` / `↓` or `j` / `k` | Move through providers |
| `Tab` | Switch between provider list and Chapter ID |
| `Enter` | Confirm selection / start download / confirm Go again or Exit |
| `←` / `→` or `h` / `l` | Choose Yes or No after a download |
| `Backspace` | Delete a character from Chapter ID |
| `Esc` | Go back / cancel |
| `Ctrl+C` / `Ctrl+Q` | Quit |

### ❓ Example

> Using `Comic Action` as an example.

If the chapter URL is:

```md
https://comic-action.com/episode/2550912965914166712
```

You have to use just the ID:

```md
2550912965914166712
```

### 🔑 Auth Setup

> Using `Comic Action` as an example.

Create `cookie.json` in root directory:

```json
[
    {
        "domain": "comic-action.com",
        "expirationDate": 1786178421.644756,
        "hostOnly": true,
        "httpOnly": true,
        "name": "glsc",
        "path": "/",
        "sameSite": null,
        "secure": true,
        "session": false,
        "storeId": null,
        "value": "COOKIE_VALUE"
    }
]
```

> Use browser devtools to extract fresh cookie values, or use this [extension](https://cookie-editor.com), just hit export and select json.

### 📜 License

This project is available under the [MIT License](LICENSE).

### 📢 Disclaimer

This tool is intended for `educational` and `personal use` only. Please respect the terms of service of each provider and any applicable copyright laws.