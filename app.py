import streamlit as st
import json
import requests
import time
import pydeck as pdk
import pandas as pd
from datetime import datetime

st.set_page_config(page_title="AI Trip Planner", page_icon="✈️", layout="wide")

st.markdown("""
<style>
.main-title {
    font-size: 2.5rem; font-weight: 700;
    background: linear-gradient(135deg, #667eea, #764ba2);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.day-header {
    background: linear-gradient(135deg, #667eea22, #764ba222);
    padding: 0.5rem 1rem; border-radius: 8px;
    font-weight: 600; font-size: 1.1rem; margin-top: 1rem;
}
.stButton > button {
    background: linear-gradient(135deg, #667eea, #764ba2);
    color: white; border: none; border-radius: 8px; font-weight: 600;
}
</style>
""", unsafe_allow_html=True)

# Session state
for k, v in {"itinerary_text": "", "pois": [], "city_coords": None, "generated": False, "agent_log": []}.items():
    if k not in st.session_state:
        st.session_state[k] = v

HEADERS = {"User-Agent": "TripPlannerCapstone/1.0 (student@example.com)"}

# ── FREE API TOOLS ──────────────────────────────────────────────

def geocode_city(city):
    try:
        time.sleep(1)
        r = requests.get("https://nominatim.openstreetmap.org/search",
                         params={"q": city, "format": "json", "limit": 1},
                         headers=HEADERS, timeout=10)
        data = r.json()
        if not data:
            return {"error": "City not found"}
        coords = {"city": city, "lat": float(data[0]["lat"]), "lon": float(data[0]["lon"])}
        st.session_state.city_coords = coords
        return coords
    except Exception as e:
        return {"error": str(e)}

def search_pois(city, category, limit=8):
    try:
        geo = geocode_city(city)
        if "error" in geo:
            return {"pois": []}
        lat, lon = geo["lat"], geo["lon"]
        tag_map = {
            "restaurant": '["amenity"="restaurant"]',
            "museum":     '["tourism"="museum"]',
            "park":       '["leisure"="park"]',
            "attraction": '["tourism"="attraction"]',
            "tourism":    '["tourism"~"museum|attraction|viewpoint"]',
        }
        tag = tag_map.get(category, '["tourism"~"museum|attraction"]')
        query = f'[out:json][timeout:25];(node{tag}(around:8000,{lat},{lon});way{tag}(around:8000,{lat},{lon}););out center {limit};'
        r = requests.post("https://overpass-api.de/api/interpreter", data=query, timeout=30)
        elements = r.json().get("elements", [])
        pois = []
        for el in elements:
            tags = el.get("tags", {})
            name = tags.get("name")
            if not name:
                continue
            elat = el.get("lat") if el["type"] == "node" else el.get("center", {}).get("lat")
            elon = el.get("lon") if el["type"] == "node" else el.get("center", {}).get("lon")
            if elat and elon:
                pois.append({"name": name, "category": category, "lat": elat, "lon": elon,
                             "opening_hours": tags.get("opening_hours", ""),
                             "website": tags.get("website", "")})
        st.session_state.pois.extend(pois)
        return {"pois": pois}
    except Exception as e:
        return {"pois": [], "error": str(e)}

def get_travel_guide(city):
    try:
        r = requests.get("https://en.wikivoyage.org/w/api.php",
                         params={"action": "query", "titles": city, "prop": "extracts",
                                 "exintro": True, "explaintext": True, "format": "json", "redirects": 1},
                         headers=HEADERS, timeout=10)
        pages = r.json().get("query", {}).get("pages", {})
        page = next(iter(pages.values()))
        return page.get("extract", "")[:2500]
    except:
        return ""

# ── GROQ AI CALL (Free, fast, no credit card) ──────────────────

def call_groq(api_key, prompt):
    """Call Groq API - free tier: 30 req/min, 14,400 req/day"""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system", "content": "You are an expert travel planning AI. Write detailed, practical, personalized travel itineraries."},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 4000,
        "temperature": 0.7
    }
    r = requests.post("https://api.groq.com/openai/v1/chat/completions",
                      headers=headers, json=payload, timeout=60)
    if r.status_code == 401:
        raise Exception("Invalid API key. Check your Groq API key.")
    if r.status_code == 429:
        raise Exception("Rate limit hit. Wait 30 seconds and try again.")
    if r.status_code != 200:
        raise Exception(f"Groq API error {r.status_code}: {r.text}")
    return r.json()["choices"][0]["message"]["content"]

# ── AGENT RUNNER ────────────────────────────────────────────────

def run_agent(city, days, interests, api_key, log_placeholder):
    st.session_state.pois = []
    st.session_state.agent_log = []
    interests_str = ", ".join(interests) if interests else "general sightseeing"

    def log(msg):
        st.session_state.agent_log.append(msg)
        log_placeholder.info("\n\n".join(st.session_state.agent_log[-4:]))

    log(f"📍 Step 1/5 — Geocoding {city}...")
    geocode_city(city)

    log(f"📖 Step 2/5 — Fetching Wikivoyage travel guide (RAG)...")
    guide_text = get_travel_guide(city)
    time.sleep(1)

    log(f"🏛️ Step 3/5 — Searching tourist attractions & museums...")
    tourism_data = search_pois(city, "tourism", 8)
    time.sleep(2)
    museum_data  = search_pois(city, "museum", 5)
    time.sleep(2)

    log(f"🍽️ Step 4/5 — Searching restaurants...")
    restaurant_data = search_pois(city, "restaurant", 8)
    time.sleep(2)

    log(f"🌿 Step 5/5 — Searching parks...")
    park_data = search_pois(city, "park", 5)
    time.sleep(1)

    def fmt(data):
        pois = data.get("pois", [])
        return "\n".join(f"  - {p['name']}" for p in pois) if pois else "  (use well-known places)"

    log("🤖 Generating itinerary with AI...")

    prompt = f"""Create a detailed {days}-day travel itinerary for {city}.

TRAVELER INTERESTS: {interests_str}

=== REAL DATA FROM OPENSTREETMAP & WIKIVOYAGE ===

WIKIVOYAGE GUIDE:
{guide_text}

REAL TOURIST SPOTS & MUSEUMS:
{fmt(tourism_data)}
{fmt(museum_data)}

REAL RESTAURANTS:
{fmt(restaurant_data)}

REAL PARKS:
{fmt(park_data)}

INSTRUCTIONS:
- Use the REAL place names above wherever possible
- Format: Day 1, Day 2... with Morning / Afternoon / Evening sections
- Add practical tips: best time to visit, what to eat, how to get around
- Be specific and detailed

Write the full {days}-day itinerary:"""

    result = call_groq(api_key, prompt)
    log_placeholder.success("✅ Itinerary ready!")
    return result

# ── MAP ─────────────────────────────────────────────────────────

def render_map():
    if not st.session_state.pois:
        st.info("🗺️ Generate an itinerary to see POIs on the map.")
        return
    df = pd.DataFrame(st.session_state.pois)
    color_map = {"tourism": [102,126,234,200], "restaurant": [255,99,71,200],
                 "museum": [118,75,162,200], "park": [46,160,67,200],
                 "attraction": [255,165,0,200]}
    df["color"] = df["category"].map(lambda c: color_map.get(c, [150,150,150,200]))
    coords = st.session_state.city_coords
    view = pdk.ViewState(
        latitude=coords["lat"] if coords else df["lat"].mean(),
        longitude=coords["lon"] if coords else df["lon"].mean(),
        zoom=13, pitch=30)
    st.pydeck_chart(pdk.Deck(
        layers=[pdk.Layer("ScatterplotLayer", data=df, get_position=["lon","lat"],
                          get_color="color", get_radius=120, pickable=True)],
        initial_view_state=view,
        tooltip={"text": "{name}\n{category}"}), use_container_width=True)
    st.markdown("🔵 Tourism &nbsp; 🔴 Restaurant &nbsp; 🟣 Museum &nbsp; 🟢 Park &nbsp; 🟠 Attraction",
                unsafe_allow_html=True)

# ── PERSISTENCE ─────────────────────────────────────────────────

def save_state(city, days, itinerary):
    try:
        with open("data/app_state.json", "w") as f:
            json.dump({"city": city, "days": days, "itinerary": itinerary,
                       "pois": st.session_state.pois,
                       "saved_at": datetime.now().isoformat()}, f, indent=2)
    except: pass

def load_state():
    try:
        with open("data/app_state.json") as f:
            return json.load(f)
    except: return {}

def save_feedback(city, itinerary, rating, comment):
    try:
        with open("data/feedback.jsonl", "a") as f:
            json.dump({"timestamp": datetime.now().isoformat(), "city": city,
                       "snippet": itinerary[:200], "rating": rating, "comment": comment}, f)
            f.write("\n")
    except: pass

# ── SIDEBAR ─────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## ✈️ Trip Settings")

    import os
    env_key = os.environ.get("GROQ_API_KEY", "")

    api_key = st.text_input("Groq API Key", type="password",
                            value=env_key,
                            placeholder="gsk_...",
                            help="Free at console.groq.com — no credit card!")
    st.success("✅ 100% FREE — 30 req/min free tier")
    st.caption("Get key: [console.groq.com](https://console.groq.com) → API Keys → Create")

    st.divider()
    city     = st.text_input("🌍 Destination City", value="Paris")
    days     = st.slider("📅 Trip Duration (days)", 1, 10, 3)
    interests = st.multiselect("🎯 Your Interests",
                               ["History & Culture","Food & Dining","Nature & Parks",
                                "Museums & Art","Shopping","Adventure","Architecture","Local Experiences"],
                               default=["History & Culture","Food & Dining"])
    st.divider()
    generate_btn = st.button("🚀 Generate Itinerary", use_container_width=True)

    if st.button("📂 Load Last Saved", use_container_width=True):
        saved = load_state()
        if saved.get("itinerary"):
            st.session_state.itinerary_text = saved["itinerary"]
            st.session_state.pois = saved.get("pois", [])
            st.session_state.generated = True
            st.success(f"Loaded: {saved.get('city','?')}")
        else:
            st.info("No saved itinerary.")

    st.divider()
    st.markdown("**All APIs FREE 🎉**")
    st.markdown("- 🤖 Groq LLaMA 3.3 70B\n- 🗺️ OpenStreetMap\n- 📍 Nominatim\n- 📖 Wikivoyage")

# ── MAIN ────────────────────────────────────────────────────────

st.markdown('<div class="main-title">AI Trip Planner Agent</div>', unsafe_allow_html=True)
st.markdown('<p style="color:#888">Powered by Groq LLaMA 3.3 (Free) · OpenStreetMap · Wikivoyage RAG</p>', unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["🗺️ Itinerary & Map", "📊 POI Details", "💬 Feedback"])

with tab1:
    col1, col2 = st.columns([1, 1])
    with col1:
        st.subheader("Your Itinerary")
        if generate_btn:
            if not api_key:
                st.error("Please enter your Groq API key in the sidebar.")
            elif not city:
                st.error("Please enter a destination city.")
            else:
                log_ph = st.empty()
                with st.spinner(f"Planning your {days}-day trip to {city}..."):
                    try:
                        itinerary = run_agent(city, days, interests, api_key, log_ph)
                        st.session_state.itinerary_text = itinerary
                        st.session_state.generated = True
                        save_state(city, days, itinerary)
                        st.success("✅ Saved!")
                    except Exception as e:
                        st.error(f"Error: {e}")

        if st.session_state.itinerary_text:
            for line in st.session_state.itinerary_text.split("\n"):
                s = line.strip().replace("**","").replace("##","").replace("#","")
                if s.lower().startswith("day"):
                    st.markdown(f'<div class="day-header">{s}</div>', unsafe_allow_html=True)
                elif s:
                    st.markdown(line)
        elif not generate_btn:
            st.info("👈 Enter your **Groq API key** and city, then click **Generate Itinerary**")
            st.markdown("""
**How to get free Groq API key (1 minute):**
1. Go to [console.groq.com](https://console.groq.com)
2. Sign up with Google/GitHub — free
3. Click **API Keys** → **Create API Key**
4. Copy key (starts with `gsk_...`) → paste in sidebar
""")

    with col2:
        st.subheader("Interactive Map")
        render_map()

with tab2:
    st.subheader("Points of Interest Found")
    if st.session_state.pois:
        df_pois = pd.DataFrame(st.session_state.pois)
        cats = ["All"] + df_pois["category"].unique().tolist()
        sel = st.selectbox("Filter by category", cats)
        df_f = df_pois if sel == "All" else df_pois[df_pois["category"] == sel]
        st.markdown(f"**{len(df_f)} places found**")
        for _, row in df_f.iterrows():
            with st.expander(f"📍 {row['name']} ({row['category']})"):
                c1, c2 = st.columns(2)
                c1.markdown(f"**Lat:** {row['lat']:.4f}")
                c2.markdown(f"**Lon:** {row['lon']:.4f}")
                if row.get("opening_hours"): st.markdown(f"🕐 {row['opening_hours']}")
                if row.get("website"):       st.markdown(f"🔗 {row['website']}")
        st.download_button("⬇️ Download CSV", df_pois.to_csv(index=False), "pois.csv", "text/csv")
    else:
        st.info("Generate an itinerary to see POI details.")

with tab3:
    st.subheader("Rate Your Itinerary")
    if st.session_state.generated:
        with st.form("feedback"):
            rating  = st.slider("Rating", 1, 5, 4, format="%d ⭐")
            comment = st.text_area("Comments")
            if st.form_submit_button("Submit"):
                save_feedback(city, st.session_state.itinerary_text, rating, comment)
                st.success("Thank you! 🙏")
        st.divider()
        try:
            with open("data/feedback.jsonl") as f:
                entries = [json.loads(l) for l in f if l.strip()]
            for e in reversed(entries[-5:]):
                st.markdown(f"⭐ **{e['rating']}/5** — {e.get('city','?')} — *{e.get('timestamp','')[:10]}*")
                if e.get("comment"): st.markdown(f"> {e['comment']}")
        except: st.info("No feedback yet.")
    else:
        st.info("Generate an itinerary first!")
