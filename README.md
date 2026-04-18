<div align="center">

# 🐦 X-Batch Media Downloader

**The ultimate Swiss Army knife for mass backing up and extracting X (Twitter) media.**

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg?style=flat-square&logo=python)](#)
[![OS: Windows](https://img.shields.io/badge/os-windows-success.svg?style=flat-square&logo=windows)](#)
[![Dependencies](https://img.shields.io/badge/dependencies-up%20to%20date-brightgreen.svg?style=flat-square)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-purple.svg?style=flat-square)](#)

*Languages: 🇺🇸 English \| [🇧🇷 Português](README.pt-br.md)*

[About](#-about) •
[Features](#-features) •
[Installation](#-installation) •
[Cookies Guide](#-cookies-guide-important)

*A premium interface built in Python (CustomTkinter) powered by `gallery-dl` and `yt-dlp` under the hood.*

</div>

---

> ### 📦 Just want to use it? No installation needed.
> Grab the ready-to-use `.exe` from the **[Releases](../../releases/latest)** tab → `X-Batch-Media-Downloader.exe` (~31 MB).<br>
> Run it, paste a profile URL, and you're good to go. Zero dependencies, zero Python, zero terminal required.

---

## 💡 About

Do you search, curate, or need to archive a lot of X content locally?

Copying and pasting links one by one on ad-heavy websites just doesn't cut it anymore. **X-Batch Media Downloader** was born to kill this problem: a native, clean (permanent dark mode), and extremely fast interface. Paste the profile link, watch it list all the media, filter exactly what you want, add organizing tags, and download everything in parallel.

<br>

## ⚡ Features

We've left the complexities of command-line scripts behind. Here is what you get out of the box:

| Feature | Detail |
| :--- | :--- |
| **🚀 Batch Downloads** | Built-in multi-threading engine. Download 10 videos simultaneously without freezing the UI. |
| **🎯 Surgical Filters** | Found a profile with 5k media files? Filter only videos with **> 50k views** or **> 1 minute** duration. |
| **⭐ Multi-Favorites** | Save profiles and scan all your favorites at the same time with a single click. |
| **🏷️ Local Library** | Forget messy folders. The app keeps a persistent history with a custom Tagging system. |
| **▶️ Embedded Player** | Watch your downloaded videos directly within the app without switching to a file explorer (powered by VLC). |

<details>
<summary><b>👀 See the rest of the technical features (Click to expand)</b></summary>

- Smart extraction and renaming (files inherit the original tweet's context and title)
- Dashboard counting your usage statistics (top consumed creators, total gigabytes, etc.)
- Background scheduling for auto-checking and scraping new media
- Export grids and tables to `.csv` or `.txt` lists
- Decoupled: Extensible Plugin system, and even its own **Local REST API (Flask)** running on port `5199` to plug into your external bots.
</details>

<br>

## 🛠 Installation

As with any good local Python application, the setup is super fast. <br>
*(Ensure Python 3.10+ is installed and added to your Windows PATH).*

**1. Clone and enter the directory**
```bash
git clone https://github.com/YOUR_USER/X-Batch-Media-Downloader.git
cd X-Batch-Media-Downloader
```

**2. Install the dependencies**
```bash
# It is recommended to run this inside a venv, but feel free
pip install -r requirements.txt
```

**3. You're ready! Just run:**
```bash
python main.py
```
> **VLC Player Note:** If you want the seamless integrated mini-player to work, install the standard [VLC Media Player for Windows](https://www.videolan.org/). If you don't have it installed, the app handles it smartly and falls back to opening your PC's default native media player.

<br>

---

<div align="center">
  <h2>🍪 Cookies Guide (IMPORTANT!)</h2>
  <img src="https://img.shields.io/badge/-Mandatory_Reading-red?style=for-the-badge" height="25">
</div>

Today, X aggressively blocks bots and tools attempting to list profiles without being "logged in". If you don't provide an authentication key (the famously known *session cookies*), the tool won't find anything except errors.

**Rest assured, the app DOES NOT steal your password. It’s simply a read-only snapshot of your browsing session and only lasts until you log out of your browser.**

### How to get and use them in 3 steps:

1. **Download the exporter extension:**
   In your browser (Chrome/Edge/Brave), search the official web store and install the **[Get cookies.txt LOCALLY](https://chrome.google.com/webstore/detail/get-cookiestxt-locally/ccpabecjkckheajnbhlgmmjdkcdgbnbn)** extension.
   
2. **Export from the official site:**
   Open a new tab, navigate to **[X.com](https://x.com)** and log in normally. While viewing your timeline, click this extension's icon at the top of your browser (it looks like a cookie) and then hit **Export** (or Download). This will download a text file named something like `x.com_cookies.txt`.

3. **Plug it into the App!** 🔥
   - Open **X-Batch Media Downloader**.
   - In the top right corner of the screen, look for the round button with the **🍪** emoji.
   - Click it and select the text file you just saved.
   - A beautiful green notification will appear at the top saying `✅ x.com_cookies.txt`.
   
*(That's it. Now the API has the exact same public reading superpowers as your Twitter account).*

---

## 🤝 Want to Contribute?

The base project runs on [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) and heavily relies on the brutal ecosystem generated by `yt-dlp` and `gallery-dl`. 
Any _Pull Request_ adding new network plugins, fixing views, or enhancing metadata extraction is extremely welcome.

1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'feat: added support for a new platform'`)
4. Push to the Branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request!

---
<div align="center">
  <i>Built with automation and insomnia ❤️ </i>
</div>
