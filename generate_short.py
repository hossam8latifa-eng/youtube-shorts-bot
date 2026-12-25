import asyncio

import json
import os
import random
import re
import subprocess
import requests
import edge_tts
from google import genai

TOPICS_FILE = "topics.json"
OUTPUT_VIDEO = "output.mp4"
VOICE_FILE = "voice.mp3"
BG_VIDEO = "background.mp4"
METADATA_FILE = "metadata.json"


def select_niche(topics_data):
    niches = topics_data["niches"]
    # 1. Explore untested niches first
    untested = [n for n in niches if n["videos_count"] == 0]
    if untested:
        chosen = random.choice(untested)
        print(f"[Niche] Exploring untested niche: {chosen['name']}")
        return chosen

    # 2. 70% exploit best performing niches (weighted by avg_views), 30% explore
    if random.random() < 0.70:
        weights = [max(n["avg_views"], 1) for n in niches]
        chosen = random.choices(niches, weights=weights, k=1)[0]
        print(f"[Niche] Focusing on top-performing niche: {chosen['name']} (avg views: {chosen['avg_views']})")
        return chosen
    else:
        chosen = random.choice(niches)
        print(f"[Niche] Exploring random niche: {chosen['name']}")
        return chosen


def generate_script_with_gemini(niche_name):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("[Gemini] No GEMINI_API_KEY found, using fallback script.")
        return {
            "title": f"{niche_name} - معلومة سريعة #Shorts",
            "script": f"هَلْ تَعْلَمُ أَنَّ مَجَالَ {niche_name} مَلِيءٌ بِالْأَسْرَارِ الْمُذْهِلَةِ؟ تَابِعْنَا يَوْمِيّاً لِاكْتِشَافِ حَقَائِقَ جَدِيدَةٍ وَمُثِيرَةٍ فِي أَقَلَّ مِنْ دَقِيقَةٍ!",
            "description": f"فيديو قصير يومي عن {niche_name}.\n#Shorts #معلومات #حقائق"
        }

    client = genai.Client(api_key=api_key)
