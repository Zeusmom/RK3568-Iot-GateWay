# -*- coding: utf-8 -*-
"""把 doc.kickpi.cn 上与 K1 MINI 相关的页面抓取为本地 Markdown 离线文档。"""
import os
import re
import sys
import html
import time
import urllib.request
import urllib.parse

BASE = "https://doc.kickpi.cn/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "wiki")

PAGES = [
    "overview/products/",
    "overview/sdk/",
    "Products/Download/Download/",
    "Products/Download/Image_Naming/",
    "Products/Beginner-Guide/KICKPI-K1MINI/",
    "Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation/",
    "Products/SDK-Compilation/RK356x-RK3588/Linux_SDK/",
    "Products/SDK-Compilation/RK356x-RK3588/Android_SDK/",
    "Products/System-Login/System-Login/",
    "Products/System-Login/Serial-Connection/",
    "Products/System-Login/Hdc-Test/",
    "Products/Extended-Operations/DeviceIdentification/",
    "Products/Peripherals-and-Interfaces/Pinout/",
    "Products/Peripherals-and-Interfaces/GPIO/",
    "Products/Peripherals-and-Interfaces/LED/",
    "Products/Peripherals-and-Interfaces/UART/",
    "Products/Peripherals-and-Interfaces/I2C/",
    "Products/Peripherals-and-Interfaces/SPI/",
    "Products/Peripherals-and-Interfaces/CAN/",
    "Products/Peripherals-and-Interfaces/PWM/",
    "Products/Peripherals-and-Interfaces/ADC/",
    "Products/Peripherals-and-Interfaces/RTC/",
    "Products/Peripherals-and-Interfaces/DTS/",
    "Products/Peripherals-and-Interfaces/LCD/",
    "Products/Peripherals-and-Interfaces/Networktest/",
    "Products/Peripherals-and-Interfaces/Audio/",
    "Products/Peripherals-and-Interfaces/PMIC/",
    "Products/Peripherals-and-Interfaces/Camera/",
    "Products/Linux-Customization/Linux_Common/",
    "Products/Linux-Customization/Linux_Rootfs/",
    "Products/Linux-Customization/Linux_Rootfs_Customization/",
    "Products/Linux-Customization/Linux_Network/",
    "Products/Linux-Customization/Linux_Remote_Access/",
    "Products/Linux-Customization/Linux_VNC/",
    "Products/Linux-Customization/Linux_QT/",
    "Products/Linux-Customization/Linux_Docker/",
    "Products/Linux-Customization/Linux_WatchDog/",
    "Products/Linux-Customization/Linux_MPP/",
    "Products/Linux-Customization/Linux_NPU_Rockchip/",
    "Products/Linux-Customization/Linux_NPU_YOLOV5S/",
    "Products/Linux-Customization/Linux_4G_5G/",
    "Products/Linux-Customization/Linux_Key_Custom/",
    "Products/Linux-Customization/Linux_LOGO/",
    "Products/Linux-Customization/Linux_Screen_Rotation/",
    "Products/Linux-Customization/Linux_Buildroot/",
    "Products/Linux-Customization/Linux_Armbian/",
    "Products/Linux-Customization/Linux_HW_Core/",
    "Products/Question/Installation/",
    "Products/Question/Peripherals/",
    "Products/Question/System/",
]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8", "ignore")


def save_img(src, page, assets_dir, cache, md_dir):
    if not src.startswith("http"):
        return None
    if src in cache:
        return cache[src]
    name = re.sub(r"[^0-9A-Za-z._-]", "_", os.path.basename(src.split("?")[0]))
    if not name:
        return None
    d = os.path.join(assets_dir, page)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, name)
    if not os.path.exists(path):
        try:
            parts = urllib.parse.urlsplit(src)
            safe = urllib.parse.urlunsplit(
                (parts.scheme, parts.netloc, urllib.parse.quote(parts.path), parts.query, parts.fragment)
            )
            req = urllib.request.Request(safe, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                open(path, "wb").write(r.read())
        except Exception as e:
            print("  img fail", name, repr(e))
            cache[src] = None
            return None
    rel = os.path.relpath(path, md_dir).replace(os.sep, "/")
    cache[src] = rel
    return rel


def conv(body, page="", assets_dir="", cache=None, url_path="", md_dir=""):
    body = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", body, flags=re.S)

    def img(m):
        tag = m.group(0)
        src = re.search(r'src="([^"]+)"', tag)
        alt = re.search(r'alt="([^"]*)"', tag)
        if not src:
            return ""
        rel = save_img(src.group(1), page, assets_dir, cache, md_dir) if page else None
        return "\n![" + (alt.group(1) if alt else "image") + "](" + (rel or src.group(1)) + ")\n"

    body = re.sub(r"<img[^>]*>", img, body)

    def anchor(m):
        tag = m.group(0)
        href = re.search(r'href="([^"]+)"', tag)
        text = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()
        if not text or text == "¶":
            return ""
        if not href:
            return text
        u = href.group(1)
        if not u.startswith("http"):
            u = urllib.parse.urljoin(BASE + url_path, u)
        return "[" + (text or u) + "](" + u + ")"

    body = re.sub(r"<a [^>]*>(.*?)</a>", anchor, body, flags=re.S)

    def table(m):
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", m.group(0), re.S)
        out = []
        for i, r in enumerate(rows):
            cells = re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)
            cells = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip() for c in cells]
            out.append("| " + " | ".join(cells) + " |")
            if i == 0:
                out.append("|" + "---|" * len(cells))
        return "\n" + "\n".join(out) + "\n"

    body = re.sub(r"<table[^>]*>.*?</table>", table, body, flags=re.S)
    body = re.sub(
        r"<pre[^>]*>(.*?)</pre>",
        lambda m: "\n```\n" + html.unescape(re.sub(r"<[^>]+>", "", m.group(1))) + "\n```\n",
        body,
        flags=re.S,
    )
    body = re.sub(
        r"<code[^>]*>(.*?)</code>",
        lambda m: "`" + html.unescape(re.sub(r"<[^>]+>", "", m.group(1))) + "`",
        body,
        flags=re.S,
    )
    body = re.sub(
        r"<h([1-4])[^>]*>(.*?)</h\1>",
        lambda m: "\n" + "#" * int(m.group(1)) + " "
        + html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).replace("¶", "").strip()
        + "\n",
        body,
        flags=re.S,
    )
    body = re.sub(
        r"<li[^>]*>(.*?)</li>",
        lambda m: "- " + re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", m.group(1)))).strip() + "\n",
        body,
        flags=re.S,
    )
    body = re.sub(r"<br\s*/?>", "\n", body)
    body = re.sub(r"</p>", "\n", body)
    body = re.sub(r"<[^>]+>", "", body)
    body = html.unescape(body)
    body = re.sub(r"[ \t]+\n", "\n", body)
    body = re.sub(r"\n{3,}", "\n\n", body)
    return body.strip() + "\n"


def main():
    os.makedirs(OUT, exist_ok=True)
    ok = 0
    for p in PAGES:
        url = BASE + p
        dst = os.path.join(OUT, p.strip("/").replace("/", os.sep) + ".md")
        if os.path.exists(dst) and "--force" not in sys.argv:
            print("skip", p)
            ok += 1
            continue
        try:
            s = fetch(url)
            m = re.search(r"<article[^>]*>(.*?)</article>", s, re.S)
            body = m.group(1) if m else s
            title_m = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
            title = html.unescape(re.sub(r"<[^>]+>", "", title_m.group(1))).replace("¶", "").strip() if title_m else p
            page = p.strip("/").replace("/", "_")
            cache = {}
            assets_dir = os.path.join(OUT, "assets")
            text = f"> 来源: {url}\n\n# {title}\n\n" + conv(body, page, assets_dir, cache, p, os.path.dirname(dst))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, "w", encoding="utf-8").write(text)
            print("ok  ", p, len(text))
            ok += 1
        except Exception as e:
            print("fail", p, repr(e))
        time.sleep(0.2)
    print(f"done {ok}/{len(PAGES)}")


if __name__ == "__main__":
    main()
