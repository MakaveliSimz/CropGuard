"""Shared visual elements for the approved CropGuard design."""

from base64 import b64encode
from html import escape
from pathlib import Path
from urllib.parse import urlencode

import streamlit as st

MARK = "approved-mark.webp" if (Path(__file__).parent / "static/approved-mark.webp").is_file() else "logo.svg"

PAGES = {
    "home": ("", "Home", "home"),
    "check": ("check", "Check My Crop", "leaf"),
    "protect": ("protect", "Protect My Crop", "shield"),
    "help": ("help", "Get Help", "help"),
    "about": ("about", "About", "info"),
}

# Small, locally rendered interface icons.
ICONS = {
    "home": '<path d="m2 11 10-8 10 8M5 10v10h5v-6h4v6h5V10"/>',
    "leaf": '<path d="M5 19C2 8 13 4 21 3c0 10-4 18-14 16M3 22 16 9"/>',
    "shield": '<path d="M12 2 3 6v5c0 5 4 9 9 11 5-2 9-6 9-11V6z"/><path d="m8 12 3 3 5-6"/>',
    "help": '<circle cx="12" cy="12" r="10"/><path d="M9 9a3 3 0 1 1 4 3c-1 .4-1 1-1 2m0 3h.01"/>',
    "info": '<circle cx="12" cy="12" r="10"/><path d="M12 11v6m0-10h.01"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><ellipse cx="12" cy="12" rx="4.5" ry="10"/><path d="M2 12h20"/>',
    "camera": '<path d="M3 6h4l2-3h6l2 3h4v14H3z"/><circle cx="12" cy="13" r="4"/>',
    "arrow": '<path d="M4 12h15m-6-6 6 6-6 6"/>',
    "weather": '<path d="M7 12a5 5 0 1 1 9-5M8 2l1 2M2 7l2 1m12-5-1 2"/><path d="M7 20a4 4 0 1 1 .8-8 6 6 0 0 1 11.4-.6A4.4 4.4 0 0 1 19 20Z"/>',
    "handshake": '<path d="m2 12 4-6 4 2m12 4-4-6-3 1-4-.7-4 5 1 1.5 3-1.5 6 5m5-4-4 4-1 3-3 1-7-3-5-5"/>',
    "chart": '<path d="M3 3v18h18M7 17v-3m5 3v-6m5 6V8M7 10l5-4 3 1 6-4"/>',
}


def icon(name):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="black" '
           f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')
    encoded = b64encode(svg.encode("ascii")).decode("ascii")
    return f'<span class="cg-icon" style="--cg-icon:url(data:image/svg+xml;base64,{encoded})" aria-hidden="true"></span>'


def route(page, country=None, **params):
    if country:
        params["country"] = country
    query = f"?{escape(urlencode(params))}" if params else ""
    return f"./{PAGES[page][0]}{query}"


def header(page, countries, country):
    links = []
    for key, (_, label, symbol) in PAGES.items():
        active = ' aria-current="page"' if key == page else ""
        links.append(f'<a href="{route(key, country)}"{active}>{icon(symbol)}<span>{label}</span></a>')
    options = "".join(
        f'<a href="{route(page, name, **preserved_view(page))}">{escape(name)}</a>' for name in countries
    )
    picker = ""
    if countries:
        label = escape(country or "Select Country")
        picker = (f'<details class="cg-country"><summary aria-label="Select country">{icon("globe")}'
                  f'<span>{label}</span><span aria-hidden="true">⌄</span></summary>'
                  f'<div class="cg-country-list">{options}</div></details>')
    st.html(f"""
<header class="cg-header">
  <a class="cg-brand" href="{route('home', country)}">
    <img src="./app/static/{MARK}" alt="">
    <span><strong>CropGuard</strong><small>Climate-Smart Agricultural Intelligence</small></span>
  </a>
  <nav aria-label="Main navigation">{''.join(links)}</nav>
  {picker}
</header>
""")


def preserved_view(page):
    return {"view": "climate"} if page == "protect" and st.query_params.get("view") == "climate" else {}


def style():
    st.html(Path(__file__).with_name("style.html"))


def footer():
    st.html("""
<footer class="cg-footer">
  <img src="./app/static/footer-waves.svg" alt="">
  <p>Developed by Simbarashe Simbanegavi</p>
</footer>
""")


def home():
    country = st.session_state.get("country")
    items = (
        ("check", "Check My Crop", "Check a maize or tomato leaf photo.", "leaf", "green", {}),
        ("protect", "Protect My Crop", "See when to scout for leaf diseases.", "weather", "blue", {}),
        ("help", "Get Help", "Find extension services and mapped shops.", "handshake", "orange", {}),
        ("protect", "Learn & Plan", "Explore historical climate for your area.", "chart", "purple", {"view": "climate"}),
    )
    cards = "".join(
        f'<a class="cg-service cg-service-{color}" href="{route(page, country, **params)}">'
        f'<span class="cg-service-icon">{icon(symbol)}</span><span class="cg-service-copy">'
        f'<strong>{escape(title)}</strong><span>{description}</span></span>'
        f'<span class="cg-service-arrow">{icon("arrow")}</span></a>'
        for page, title, description, symbol, color, params in items
    )
    st.html(f"""
<div class="cg-home">
  <section class="cg-hero" aria-label="CropGuard introduction">
    <div class="cg-hero-copy">
      <div class="cg-title"><img src="./app/static/{MARK}" alt=""><h1>CropGuard</h1></div>
      <p class="cg-subtitle">Climate-Smart Agricultural Intelligence</p>
      <p class="cg-tagline">Identify diseases. Anticipate risks. Protect your harvest.</p>
      <p class="cg-description">Check a crop photo, explore local climate history, and find agricultural help across all 16 SADC countries.</p>
      <a class="cg-start" href="{route('check', country)}">{icon('camera')}
        <span><strong>Start Now</strong><small>Check My Crop</small></span>{icon('arrow')}</a>
    </div>
    <nav class="cg-services" aria-label="CropGuard services">{cards}</nav>
  </section>
  <section class="cg-facts" aria-label="Coverage and climate history">
    <div>{icon('globe')}<span><strong>16 SADC Countries</strong><small>Selectable locations</small></span></div>
    <div>{icon('leaf')}<span><strong>30 Years</strong><small>Climate history (1991–2020)</small></span></div>
    <div>{icon('shield')}<span><strong>Field Guidance</strong><small>Scouting and prevention</small></span></div>
    <div class="cg-message">Together for food security<br>in Southern Africa</div>
  </section>
</div>
""")
