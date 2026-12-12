"""CropGuard page views. All model inference and data logic lives in the FastAPI backend."""

import base64
import calendar
import json
import os
from pathlib import Path

import altair as alt
import pandas as pd
import requests
import streamlit as st

from presentation import icon, route

API = os.environ.get("CROPGUARD_API_URL", "http://127.0.0.1:8000").rstrip("/")
GREEN, GOLD = "#28774d", "#bd880e"
LEVEL_COLORS = {"Lower": "#e0eddf", "Moderate": "#f1cb65", "Higher": "#216344"}
MONTHS = list(calendar.month_name)[1:]

def intro(title, description, symbol, image="field-young-maize.webp"):
    st.html(f'<section class="cg-intro" style="--cg-photo:url(./app/static/{image})">'
            f'<div>{icon(symbol)}<h1>{title}</h1><p>{description}</p></div></section>')


def api_get(path, **params):
    response = requests.get(f"{API}{path}", params=params, timeout=30)
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=3600, show_spinner=False)
def cached_get(path, **params):
    return api_get(path, **params)


def referral_box(assistance):
    country = assistance["coverage"]["country"]
    ext = assistance.get("extension")
    who = ext["name"] if ext else "your local agricultural extension office"
    st.warning(f"**Before buying or applying chemicals** · {assistance['referral']} "
               f"In {country}, ask {who}.")


def country_names():
    return [entry["country"] for entry in cached_get("/api/countries")]


def select_country(key):
    choice = st.session_state[key]
    st.session_state["country"] = choice
    st.query_params["country"] = choice


def country_picker(key):
    countries = country_names()
    default = st.session_state.get("country", "Zimbabwe")
    return st.selectbox("Your country", countries, index=countries.index(default), key=key,
                        on_change=select_country, args=(key,))


def locality_picker(country, key):
    places = [place for place in cached_get("/api/localities") if place["country"] == country]
    names = [place["locality"] for place in places]
    scope = f"{key}-{country}"
    with st.expander("Find the closest climate point by coordinates"):
        with st.form(f"{scope}-coordinates", clear_on_submit=True):
            lat, lon = st.columns(2)
            latitude = lat.number_input("Latitude", -35.0, 6.0, value=None, format="%.4f")
            longitude = lon.number_input("Longitude", 10.0, 64.0, value=None, format="%.4f")
            locate = st.form_submit_button("Find closest point")
        if locate:
            if latitude is None or longitude is None:
                st.warning("Enter both latitude and longitude.")
            else:
                near = api_get("/api/nearest", latitude=latitude, longitude=longitude, country=country)
                st.session_state[scope] = near["locality"]
                st.session_state[f"{scope}-distance"] = near["distance_km"]
        if f"{scope}-distance" in st.session_state:
            st.caption(f"Closest point is about {st.session_state[f'{scope}-distance']:.0f} km away.")
    name = st.selectbox("Town or climate point", names, key=scope)
    place = next(point for point in places if point["locality"] == name)
    if len(places) == 1:
        st.caption(f"{country} has one climate point. Conditions on your farm may differ.")
    if place["same_grid_cell_as"]:
        st.caption(f"This point shares historical climate estimates with {place['same_grid_cell_as']}.")
    return place


QUALITY_TEXT = {
    "too_small": "The photo is too small. Move closer or use a higher camera setting.",
    "blurry": "The photo looks blurry. Hold the phone still and tap the leaf on screen to focus.",
    "too_dark": "The photo is too dark. Take it in daylight.",
    "too_bright": "The photo is too bright. Avoid direct glare; shade the leaf with your body.",
}


def check():
    intro("Check My Crop", "Get a preliminary assessment from a clear maize or tomato leaf photo.", "leaf")
    st.warning("**Experimental photo check.** Always confirm the result with an agricultural extension "
               "officer before buying or applying chemicals. Follow the current local product label.")
    if not api_get("/api/health")["model_available"]:
        st.info("The photo check is currently unavailable. You can still contact an extension service.")
        st.markdown(f'[Get Help]({route("help", st.session_state.get("country"))})')
        return
    upload, guide = st.columns([2, 1])
    with guide.container(border=True):
        st.markdown("### Take a clear leaf photo")
        st.markdown("- Fill the frame with one leaf.\n- Use daylight and avoid glare.\n"
                    "- Hold the camera steady and keep the spots in focus.")
        st.caption("The pilot used a small set of web images. Field performance in southern Africa is unknown.")
    with upload.container(border=True):
        country = country_picker("check-country")
        crop = st.radio("Crop in the photo", ["maize", "tomato"], horizontal=True, format_func=str.title)
        covered = {"maize": "gray leaf spot", "tomato": "early blight and late blight"}[crop]
        st.caption(f"Pilot coverage for {crop} includes {covered} and healthy leaves.")
        source = st.radio("Photo source", ["Upload a photo", "Use my camera"], horizontal=True)
        photo = (st.file_uploader("Leaf photo (up to 10 MB)", type=["jpg", "jpeg", "png", "webp"],
                                  max_upload_size=10)
                 if source == "Upload a photo" else st.camera_input("Take a photo of the leaf"))
        submit = st.button("Check this photo", type="primary", disabled=photo is None)
    if not submit:
        return
    with st.spinner("Checking the photo…"):
        response = requests.post(
            f"{API}/api/assess", data=dict(crop=crop, country=country),
            files={"image": (photo.name or "photo.jpg", photo.getvalue(), photo.type)}, timeout=60,
        )
    if response.status_code == 503:
        st.info("The photo check is currently unavailable. Please try again later or contact an extension officer.")
        return
    if response.status_code != 200:
        st.error(response.json().get("detail", "The photo check failed. Please try again."))
        return
    st.subheader("Your photo check")
    result, preview = st.columns([2, 1])
    preview.image(photo.getvalue(), caption="Photo assessed", width=240)
    assessment = response.json()
    with result:
        show_assessment(assessment, crop)
    if assessment["decision"] == "preliminary_match" and assessment.get("heatmap_png"):
        with preview.expander("What influenced this result?"):
            st.image(base64.b64decode(assessment["heatmap_png"]), width="stretch")
            st.caption("Warmer areas influenced the model's suggestion more. They may include background "
                       "details. This cannot locate disease or confirm the result.")


def show_assessment(result, crop):
    decision = result["decision"]
    if decision == "retake":
        st.warning("**Please take another photo.** CropGuard could not check this one.")
        for problem in result["quality"]["problems"]:
            st.markdown(f"- {QUALITY_TEXT[problem]}")
    elif decision == "not_recognised":
        st.warning(f"**CropGuard is not sure this is a {crop} leaf it can check.** It may be a different crop, "
                   "not a leaf, or a view the model has not learned. Try a close, clear photo of one leaf, or ask "
                   "your extension officer.")
    elif decision == "untested_condition":
        top = result["top_label"].replace("corn", "maize")
        st.warning(f"**CropGuard cannot give an answer for this photo.** The model leans towards *{top}*, a problem "
                   "CropGuard has not tested, so it will not suggest a result. Please show the plant to your "
                   "extension officer.")
    elif decision == "uncertain":
        st.warning("**CropGuard is not sure.** Several possibilities look similar for this photo, so it will not "
                   "pick one. Please show the plant to your extension officer.")
    else:
        info = result["info"]
        if info["healthy"]:
            st.success(f"**Preliminary result · {info['name']}**   {info['what_it_looks_like']}")
        else:
            st.warning(f"**Possible problem · {info['name']}**. An extension officer can help confirm the cause.")
            st.markdown(f"**What it looks like:** {info['what_it_looks_like']}")
            st.markdown(f"**Weather that helps it:** {info['weather']}")
        st.markdown(f"**Could it be something else?** {info['lookalikes']}")
        st.markdown("**What you can do now (no chemicals needed):**")
        for step in info["prevention"]:
            st.markdown(f"- {step}")
    referral_box(result["assistance"])
    st.caption("Chemical advice: " + result["assistance"]["chemical_advice"]["reason"])


def chart(spec):
    st.altair_chart(spec.configure_view(strokeWidth=0).configure_axis(
        gridColor="#e7eee7", labelColor="#284436", titleColor="#284436"
    ), width="stretch", theme=None)


def climate_charts(summary):
    metric = st.radio("Climate measure", ["Rainfall", "Temperature", "Humidity"], horizontal=True)
    average, low, high, unit, spread = {
        "Rainfall": ("rain_mm", "rain_p10", "rain_p90", "mm", "10th–90th percentile"),
        "Temperature": ("temperature_c", "temperature_min", "temperature_max", "°C", "historical min–max"),
        "Humidity": ("humidity_pct", "humidity_min", "humidity_max", "%", "historical min–max"),
    }[metric]
    frame = pd.DataFrame(summary["normals"]).merge(pd.DataFrame(summary["spread"]), on=["month", "month_name"])
    hover = alt.selection_point(fields=["month_name"], on="pointerover", clear="pointerout", empty=False)
    base = alt.Chart(frame).encode(x=alt.X("month_name:N", sort=frame["month_name"].tolist(),
                                         axis=alt.Axis(labelAngle=0), title=None))
    domain = [0, 100] if metric == "Humidity" else alt.Undefined
    scale = alt.Scale(zero=metric != "Temperature", domain=domain)
    band = base.mark_area(color="#cce3ce", opacity=.7).encode(
        y=alt.Y(f"{low}:Q", title=f"{metric} ({unit})", scale=scale), y2=f"{high}:Q")
    line = base.mark_line(color=GREEN, strokeWidth=3, point=True).encode(
        y=f"{average}:Q", order="month:Q")
    cursor = base.mark_rule(color=GOLD, strokeWidth=2).encode(
        opacity=alt.condition(hover, alt.value(.8), alt.value(0)))
    targets = base.mark_point(opacity=0, size=160).encode(
        y=f"{average}:Q",
        tooltip=[alt.Tooltip("month_name:N", title="Month"),
                 alt.Tooltip(f"{average}:Q", title=f"Average ({unit})", format=".1f"),
                 alt.Tooltip(f"{low}:Q", title=f"Lower bound ({unit})", format=".1f"),
                 alt.Tooltip(f"{high}:Q", title=f"Upper bound ({unit})", format=".1f")],
    ).add_params(hover)
    chart((band + line + cursor + targets).properties(height=270))
    st.caption(f"Line shows the monthly average. Shading shows the {spread} across 1991–2020.")


@st.cache_data(ttl=3600, show_spinner=False)
def season_advice(**payload):
    response = requests.post(f"{API}/api/advisory", timeout=30, json=payload)
    response.raise_for_status()
    return response.json()


def protect():
    intro("Protect My Crop", "Explore historical weather and plan when to scout for common leaf diseases.", "shield", "hero-maize.webp")
    with st.container(border=True):
        st.subheader("Set up your season")
        location, growing, timing = st.columns(3)
        with location:
            country = country_picker("protect-country")
            place = locality_picker(country, "protect-place")
        with growing:
            crop = st.radio("Crop", ["maize", "tomato"], horizontal=True, format_func=str.title)
            system = st.radio("Water source", ["rainfed", "irrigated"], horizontal=True,
                              format_func={"rainfed": "Rain-fed", "irrigated": "Irrigated"}.get)
        with timing:
            start = st.selectbox("Planting month", MONTHS, index=10)
            length = st.slider("Months in the field", 2, 8, 5 if crop == "maize" else 4)
    start_month = MONTHS.index(start) + 1
    summary = cached_get("/api/climate", country=country, locality=place["locality"])
    advice = season_advice(country=country, locality=place["locality"], crop=crop,
                           start_month=start_month, months=length, system=system)
    default_tab = "Historical climate" if st.query_params.get("view") == "climate" else "Disease watch"
    watch, climate = st.tabs(["Disease watch", "Historical climate"], default=default_tab)
    with watch:
        disease_watch(advice)
    with climate:
        historical_climate(summary, country, place, start_month, length)


def disease_watch(advice):
    st.subheader("Disease watch for your season")
    st.warning("Watch levels reflect historical weather suitability. They cannot forecast disease or confirm an outbreak.")
    for note in advice["notes"]:
        st.caption(note)
    cells = []
    for disease in advice["diseases"]:
        for month in disease["months"]:
            cells.append(dict(disease=disease["name"], month=month["month_name"], level=month["level"].title(),
                              why="; ".join(month["reasons"])))
    frame = pd.DataFrame(cells)
    frame["symbol"] = frame["level"].str[0]
    season = advice["season"]
    grid = alt.Chart(frame).encode(x=alt.X("month:N", sort=season, title=None, axis=alt.Axis(orient="top")),
                                   y=alt.Y("disease:N", title=None, axis=alt.Axis(labelLimit=98)))
    details = ["disease", "month", "level", alt.Tooltip("why", title="Why")]
    heat = grid.mark_rect(cornerRadius=4, stroke="white", strokeWidth=2).encode(
        color=alt.Color("level:N", scale=alt.Scale(domain=list(LEVEL_COLORS), range=list(LEVEL_COLORS.values())),
                        legend=alt.Legend(title="Watch level", orient="bottom")),
        tooltip=details)
    text = grid.mark_text(fontSize=11).encode(
        text=alt.Text("symbol:N"), tooltip=details,
        color=alt.condition(alt.datum.level == "Higher", alt.value("white"), alt.value("#1a1a1a")))
    chart((heat + text).properties(height=48 * len(advice["diseases"]) + 20))
    st.caption("L · Lower    M · Moderate    H · Higher. Hover or tap a month for the weather factors.")

    for disease in advice["diseases"]:
        with st.expander(disease["name"], expanded=True):
            if disease["higher_watch_months"]:
                st.markdown(f"👀 Watch most closely in: **{', '.join(disease['higher_watch_months'])}**")
            else:
                st.markdown("No month in your season reached *higher watch*. Keep checking anyway, because "
                            "local weather and wet leaves vary.")
            st.markdown(f"**Weather that helps it:** {disease['weather']}")
            st.markdown(f"**How to check:** {disease['monitoring']}")
            st.markdown("**How to prevent it:**")
            for step in disease["prevention"]:
                st.markdown(f"- {step}")

    referral_box(advice["assistance"])


def historical_climate(summary, country, place, start_month, length):
    st.subheader(f"Historical climate near {place['locality']}")
    climate_point_map(place, "Map of the selected climate point")
    average, wettest, rainy = st.columns(3)
    average.metric("Average annual rainfall", f"{summary['annual_rain_mm']:.0f} mm")
    wettest.metric("Wettest month on average", summary["wettest_month"])
    rainy.metric("Months averaging 50 mm or more", len(summary["rainy_months"]))
    climate_charts(summary)
    seasons = cached_get("/api/climate/seasons", country=country, locality=place["locality"],
                         start_month=start_month, length=length)
    frame = pd.DataFrame(seasons["seasons"])
    if not frame.empty:
        frame["season"] = frame["season_start"].astype(str)
        median = frame["rain_mm"].median()
        st.markdown(f"**Rain in your season ({seasons['months'][0]}–{seasons['months'][-1]}), year by year**")
        bars = alt.Chart(frame).mark_bar(color=GREEN, cornerRadiusEnd=3).encode(
            x=alt.X("season:N", title="Season starting", axis=alt.Axis(labelAngle=-60, labelOverlap=True)),
            y=alt.Y("rain_mm:Q", title="Season rain (mm)"),
            tooltip=[alt.Tooltip("season", title="Season starting"), alt.Tooltip("rain_mm:Q", format=".0f", title="Rain mm"),
                     alt.Tooltip("temperature_c:Q", format=".1f", title="Avg °C")])
        rule = alt.Chart(pd.DataFrame({"m": [median]})).mark_rule(color="#555", strokeDash=[4, 3]).encode(y="m:Q")
        chart((bars + rule).properties(height=230))
        st.caption(f"Dashed line: middle value ({median:.0f} mm). Seasons vary a lot from year to year.")
    st.caption(f"Source: [NASA POWER]({summary['source']['url']}), 1991–2020. "
               "These grid estimates can differ from conditions on your farm.")


def get_help():
    intro("Get Help", "Find agricultural extension services and search for mapped shops near your selected climate point.", "help", "hero-maize.webp")
    country = country_picker("help-country")
    info = cached_get(f"/api/assistance/{country}")
    extension, chemical = st.columns(2)
    with extension.container(border=True):
        st.subheader("Talk to extension")
        ext = info.get("extension")
        if ext:
            st.markdown(f"**{ext['name']}**")
            st.write(ext["open"])
            for link in ext["links"]:
                st.markdown(f"- [{link['label']}]({link['url']})")
        else:
            st.write(f"An official referral has yet to be verified for {country}. Ask your nearest agricultural "
                     "office or Ministry of Agriculture.")
    with chemical.container(border=True):
        st.subheader("Chemical guidance")
        st.write(f"CropGuard withholds product advice until it can verify current national authorization "
                 f"and approved labels for the crop and use in {country}.")
        reg = info.get("regulator")
        if reg:
            st.markdown(f"**{reg['name']}**")
            for link in reg["links"]:
                st.markdown(f"- [{link['label']}]({link['url']})")
            st.caption(reg["open"])
    referral_box(info)
    with st.container(border=True):
        st.subheader("Agricultural shops")
        st.caption("Community-mapped OpenStreetMap listings. Opening hours, contact details and stock are unverified.")
        location, distance = st.columns(2)
        with location:
            place = locality_picker(country, "help-place")
        radius = distance.select_slider("Search radius (km)", [10, 25, 50], value=25)
        climate_point_map(place, "Map of the shop search location")
        search = (country, place["locality"], radius)
        if st.button("Find mapped shops", type="primary"):
            st.session_state.pop("shop_search", None)
            with st.spinner("Looking up nearby shops…"):
                try:
                    found = api_get("/api/suppliers", latitude=place["latitude"],
                                    longitude=place["longitude"], radius_km=radius)
                except requests.RequestException:
                    st.warning("The mapped shop search is currently unavailable. Please try again later.")
                else:
                    st.session_state["shop_search"] = (search, found)
        saved_search = st.session_state.get("shop_search")
        if saved_search and saved_search[0] == search:
            shop_results(place, radius, saved_search[1])
        lat, lon = place["latitude"], place["longitude"]
        st.link_button("Open area in OpenStreetMap",
                       f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=12/{lat}/{lon}")
        st.caption("If the shop search is unavailable, open the map and search for agricultural supplies. "
                   "This shares the selected climate point with OpenStreetMap.")


@st.cache_data(show_spinner=False)
def africa_boundaries():
    path = Path(__file__).parent / "static" / "africa-boundaries.json"
    return json.loads(path.read_text(encoding="utf-8"))


def locality_map(place, markers, label_field, *, scale=740):
    borders = alt.Chart(alt.Data(values=africa_boundaries())).mark_geoshape(
        fill="#dfebd5", stroke="#8daa91", strokeWidth=0.7,
    ).encode(tooltip=alt.Tooltip("properties.name:N", title="Country"))
    points = alt.Chart(pd.DataFrame(markers)).mark_circle(size=110, stroke="white", strokeWidth=1.5).encode(
        longitude="longitude:Q", latitude="latitude:Q",
        color=alt.condition(alt.datum[label_field] == place["locality"], alt.value("#087527"), alt.value("#a76100")),
        tooltip=[alt.Tooltip(f"{label_field}:N", title="Location"),
                 alt.Tooltip("latitude:Q", format=".2f"), alt.Tooltip("longitude:Q", format=".2f")],
    )
    map_spec = (borders + points).project(
        type="mercator", center=[place["longitude"], place["latitude"]], scale=scale,
    ).properties(height=240).configure(background="#eef7fa").configure_view(strokeWidth=0)
    st.altair_chart(map_spec, width="stretch", theme=None)
    st.caption("Country outlines: Natural Earth. Boundaries are generalized.")


def climate_point_map(place, label):
    with st.expander(label, key=f"map-{label}", on_change="rerun") as panel:
        if panel.open:
            nearby = [point for point in cached_get("/api/localities") if point["country"] == place["country"]]
            locality_map(place, nearby, "locality")
            st.caption(f"Selected climate point: {place['locality']}.")


def shop_results(place, radius, found):
    if not found["results"]:
        st.info(f"No shops were returned within {radius} km of {place['locality']}.")
    else:
        markers = [dict(place, name=place["locality"]), *found["results"]]
        locality_map(place, markers, "name", scale=1150)
        for row in found["results"]:
            address = f" · {row['address']}" if row["address"] else ""
            st.markdown(f"- **{row['name']}** · {row['distance_km']} km{address} · [Map]({row['osm_url']})")
    st.caption(found["attribution"])


def about():
    intro("About CropGuard", "Climate-Smart Agricultural Intelligence for Southern African growers.", "info")
    story, photo = st.columns([3, 2])
    with story:
        st.subheader("Built for everyday crop decisions")
        st.write("CropGuard helps growers decide when to scout a crop, take a closer look at a leaf, "
                 "or ask an extension officer for help.")
        st.markdown("**Developed by Simbarashe Simbanegavi**")
    with photo:
        st.image(str(Path(__file__).parent / "static" / "field-young-maize.webp"),
                 caption="Young maize plants", width="stretch")
    st.subheader("What’s available")
    coverage = [
        ("Photo checks", "Experimental checks for maize and tomato. Performance on local farm photos is unknown."),
        ("Climate history", "Historical grid estimates from selected points in all 16 SADC countries."),
        ("Extension", "Official pathways are shown where identified. Use Get Help to check your country."),
        ("Pesticide advice", "Specific product recommendations are withheld pending authorization and label verification."),
    ]
    for column, (title, description) in zip(st.columns(2) + st.columns(2), coverage):
        with column.container(border=True):
            st.markdown(f"### {title}")
            st.write(description)
    with st.expander("Photo credits"):
        st.markdown("- [Maize plantation farm](https://commons.wikimedia.org/wiki/File:Maize_plantation_farm.jpg) "
                    "by Anitah Pezz\n- [A maize plantation](https://commons.wikimedia.org/wiki/File:A_maize_plantation.jpg) "
                    "by Tunde Akangbe\n\nBoth photos were resized and converted to WebP under "
                    "[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0).")
