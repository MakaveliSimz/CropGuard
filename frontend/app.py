"""CropGuard routes and shared application layout."""

import requests
import streamlit as st

import presentation
import views

st.set_page_config(page_title="CropGuard", page_icon="🌱", layout="wide")
presentation.style()
handlers = {
    "home": presentation.home,
    "check": views.check,
    "protect": views.protect,
    "help": views.get_help,
    "about": views.about,
}
pages = {
    key: st.Page(handlers[key], title=title, url_path=path or None, default=key == "home")
    for key, (path, title, _) in presentation.PAGES.items()
}
page = st.navigation(list(pages.values()), position="hidden")
current = next(key for key, item in pages.items() if item.url_path == page.url_path)
try:
    countries = views.country_names()
except requests.RequestException:
    countries = []
requested = st.query_params.get("country")
if requested in countries:
    st.session_state["country"] = requested
presentation.header(current, countries, st.session_state.get("country"))
try:
    page.run()
except requests.RequestException:
    st.error("CropGuard could not reach its services. Please try again shortly.")
presentation.footer()
