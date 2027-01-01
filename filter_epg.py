from datetime import datetime, timedelta
import re
import urllib.request
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup

# Списък с вашите канали: (ID за M3U/TiviMate, Име на канала, URL в tv-programa.bg)
CHANNELS = [
    ("arena-action.bg", "Arena Action", "https://tv-programa.bg/arena-action"),
    ("arena-comedy.bg", "Arena Comedy", "https://tv-programa.bg/arena-comedy"),
    ("arena-life.bg", "Arena Life", "https://tv-programa.bg"),
    ("cine-tv-plus.bg", "Cine TV Plus", "https://tv-programa.bg/cine-tv-plus"),
    ("filmbox-plus.bg", "FilmBox+", "https://tv-programa.bg/filmbox"),
    (
        "filmbox-festival.bg",
        "FilmBox+ Festival",
        "https://tv-programa.bg/filmbox-festival",
    ),
    (
        "filmbox-lovecrime.bg",
        "FilmBox+ Love&Crime",
        "https://tv-programa.bg",
    ),
    ("filmbox-one.bg", "FilmBox+ One", "https://tv-programa.bg"),
]

DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

tv = ET.Element("tv", {"generator-info-name": "Custom BG EPG"})

# Добавяне на каналите в XML
for ch_id, ch_name, _ in CHANNELS:
    ch_el = ET.SubElement(tv, "channel", {"id": ch_id})
    dn = ET.SubElement(ch_el, "display-name", {"lang": "bg"})
    dn.text = ch_name


def fetch_day_program(base_url, date_obj):
    day_slug = DAYS[date_obj.weekday()]
    url = f"{base_url}/{day_slug}"
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        html = urllib.request.urlopen(req, timeout=10).read().decode("utf-8")
    except Exception:
        return []

    soup = BeautifulSoup(html, "html.parser")
    items = []
    # Търсене на редовете с час и заглавие
    for row in soup.find_all(["tr", "li", "div"]):
        text = row.get_text(" ", strip=True)
        match = re.match(r"^(\d{2}:\d{2})\s+(.+)$", text)
        if match and len(text) < 600:
            time_str, rest = match.groups()
            parts = rest.split("  ", 1)
            title = parts[0].strip()
            desc = parts[1].strip() if len(parts) > 1 else ""
            items.append((time_str, title, desc))
    return items


# Извличане на програмата за днес и следващите 2 дни
today = datetime.now()
for ch_id, _, base_url in CHANNELS:
    all_progs = []
    for offset in range(3):
        target_date = today + timedelta(days=offset)
        day_items = fetch_day_program(base_url, target_date)
        for time_str, title, desc in day_items:
            hh, mm = map(int, time_str.split(":"))
            start_dt = target_date.replace(hour=hh, minute=mm, second=0)
            all_progs.append((start_dt, title, desc))

    # Подреждане по час и изчисляване на крайния час (stop)
    all_progs.sort(key=lambda x: x[0])
    for i in range(len(all_progs)):
        start_dt, title, desc = all_progs[i]
        if i + 1 < len(all_progs):
            stop_dt = all_progs[i + 1][0]
        else:
            stop_dt = start_dt + timedelta(hours=2)

        prog_el = ET.SubElement(
            tv,
            "programme",
            {
                "start": start_dt.strftime("%Y%m%d%H%M%S +0200"),
                "stop": stop_dt.strftime("%Y%m%d%H%M%S +0200"),
                "channel": ch_id,
            },
        )
        t_el = ET.SubElement(prog_el, "title", {"lang": "bg"})
        t_el.text = title
        if desc:
            d_el = ET.SubElement(prog_el, "desc", {"lang": "bg"})
            d_el.text = desc

tree = ET.ElementTree(tv)
ET.indent(tree, space="  ")
tree.write("epg.xml", encoding="utf-8", xml_declaration=True)
