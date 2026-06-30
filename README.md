# ✈️ AI Trip Planner Agent

> An AI-powered travel planning agent that generates personalized, day-by-day itineraries using real-time data from free public APIs — built as an Infosys Springboard AI Engineer Capstone project.

🔗 **Live Demo:** [your-app.streamlit.app](#) *(update after deployment)*

---

## 📌 Overview

This project goes beyond a simple chatbot — it's a production-style AI agent that combines **LLM reasoning**, **real-world data retrieval**, **RAG (Retrieval-Augmented Generation)**, and an **interactive map UI** to plan complete trips for any city in the world.

## ✨ Features

- 🤖 **AI Agent** powered by Groq's LLaMA 3.3 70B (fast, free inference)
- 🗺️ **Real POI Data** from OpenStreetMap's Overpass API (attractions, restaurants, museums, parks)
- 📍 **Geocoding** via Nominatim
- 📖 **RAG** — pulls live travel context from Wikivoyage
- 🗺️ **Interactive Map** with PyDeck, color-coded by category
- 💾 **Persistence** — itineraries saved to `app_state.json`, reloadable anytime
- 💬 **Feedback Loop** — star ratings + comments logged to `feedback.jsonl`
- 📊 **POI Explorer** — filterable table with CSV export

## 🏗️ Architecture

```
User Input (Streamlit UI)
        │
        ▼
AI Agent (Groq LLaMA 3.3 70B)
        │
        ▼
┌───────────────────────────────────┐
│ geocode_city        → Nominatim   │
│ search_pois         → Overpass    │
│ get_travel_guide     → Wikivoyage │
└───────────────────────────────────┘
        │
        ▼
Itinerary + PyDeck Map + Feedback
        │
        ▼
app_state.json + feedback.jsonl
```

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit |
| AI Model | Groq API (LLaMA 3.3 70B) |
| Geocoding | OpenStreetMap Nominatim |
| POI Data | OpenStreetMap Overpass API |
| RAG Source | Wikivoyage API |
| Maps | PyDeck |
| Data | Pandas, JSON |

## 🚀 Getting Started

### Prerequisites
- Python 3.8+
- Free Groq API key ([console.groq.com](https://console.groq.com))

### Installation

```bash
git clone https://github.com/YOUR_USERNAME/Trip-Planner-Agent.git
cd Trip-Planner-Agent
pip install -r requirements.txt
```

### Run Locally

```bash
streamlit run app.py
```

Open `http://localhost:8501`, paste your Groq API key in the sidebar, and generate a trip!

## 🔑 Free API Keys

| API | Key Required | Cost |
|---|---|---|
| Groq | ✅ Yes (free) | $0 |
| OpenStreetMap | ❌ No | $0 |
| Nominatim | ❌ No | $0 |
| Wikivoyage | ❌ No | $0 |

Get your free Groq key: [console.groq.com](https://console.groq.com) → Sign up → API Keys → Create

## 📁 Project Structure

```
trip-planner/
├── app.py              # Main Streamlit application
├── requirements.txt    # Python dependencies
├── README.md
└── data/
    ├── app_state.json  # Saved itinerary state
    └── feedback.jsonl  # User feedback log
```

## ✅ Capstone Requirements

- [x] Agent architecture with tool/function-style orchestration
- [x] Multi-step reasoning over real external data
- [x] Live OpenStreetMap & Nominatim integration
- [x] Wikivoyage RAG implementation
- [x] API error handling and rate-limit management
- [x] Interactive Streamlit UI with session state
- [x] PyDeck data visualization
- [x] Feedback collection system
- [x] Itinerary persistence and reload

## 📸 Screenshots

*(Add screenshots of your app here once deployed)*

## 👩‍💻 Author

**Diya Prajapati**
Java Full Stack & Web Developer | B.Sc. IT, Gujarat University
[GitHub](https://github.com/Diya2722) · [LinkedIn](https://linkedin.com/in/diya-prajapati-258a27275)

## 📄 License

This project is open source and available under the [MIT License](LICENSE).
