import json
import os
from datetime import datetime, timezone
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

TOPICS_FILE = "topics.json"
HISTORY_FILE = "video_history.json"
METADATA_FILE = "metadata.json"
VIDEO_FILE = "output.mp4"


def get_youtube_client():
    client_id = os.environ["YOUTUBE_CLIENT_ID"]
    client_secret = os.environ["YOUTUBE_CLIENT_SECRET"]
    refresh_token = os.environ["YOUTUBE_REFRESH_TOKEN"]

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=[
            "https://www.googleapis.com/auth/youtube.upload",
            "https://www.googleapis.com/auth/youtube.readonly",
        ],
    )
    creds.refresh(Request())
    return build("youtube", "v3", credentials=creds)


def update_analytics(youtube):
    if not os.path.exists(HISTORY_FILE):
        return

    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        history = json.load(f)
    with open(TOPICS_FILE, "r", encoding="utf-8") as f:
        topics_data = json.load(f)

    video_ids = [v["video_id"] for v in history["videos"]]
    if not video_ids:
        print("[Analytics] No previous videos to analyze yet.")
        return

    # Fetch statistics in batches of 50
    views_by_id = {}
    for i in range(0, len(video_ids), 50):
        batch = video_ids[i : i + 50]
        resp = youtube.videos().list(part="statistics", id=",".join(batch)).execute()
        for item in resp.get("items", []):
            views_by_id[item["id"]] = int(item["statistics"].get("viewCount", 0))

    # Update history view counts
    niche_stats = {}
    for v in history["videos"]:
        vid = v["video_id"]
        if vid in views_by_id:
            v["views"] = views_by_id[vid]
        nid = v["niche_id"]
        niche_stats.setdefault(nid, {"count": 0, "views": 0})
        niche_stats[nid]["count"] += 1
        niche_stats[nid]["views"] += v.get("views", 0)

    # Update topics.json averages
    for niche in topics_data["niches"]:
        nid = niche["id"]
        if nid in niche_stats:
            count = niche_stats[nid]["count"]
            total = niche_stats[nid]["views"]
            niche["videos_count"] = count
            niche["total_views"] = total
            niche["avg_views"] = round(total / count, 2) if count > 0 else 0

    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    with open(TOPICS_FILE, "w", encoding="utf-8") as f:
        json.dump(topics_data, f, ensure_ascii=False, indent=2)
    print("[Analytics] Updated views and niche averages.")


def sanitize_tags(raw_tags):
    tags = []
    total_len = 0
    for t in raw_tags or []:
        t = str(t).strip().lstrip("#")
        if not t or t in tags:
            continue
        if total_len + len(t) + 1 > 450:
            break
        tags.append(t)
        total_len += len(t) + 1
    return tags


def upload_video(youtube):
    with open(METADATA_FILE, "r", encoding="utf-8") as f:
        meta = json.load(f)

    title = meta["title"].strip()
    if "#shorts" not in title.lower():
        title = f"{title[:90]} #Shorts"
    description = meta["description"].strip()
    if "#shorts" not in description.lower():
        description = f"{description}\n#Shorts"

    tags = sanitize_tags(meta.get("tags") or ["Shorts", "حقائق", "أسرار", "معلومات", "غرائب", meta.get("niche_name", "")])

    body = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": tags,
            "categoryId": "27",
            "defaultLanguage": "ar",
            "defaultAudioLanguage": "ar",
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(VIDEO_FILE, mimetype="video/mp4", resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"[Upload] Progress: {int(status.progress() * 100)}%")

    video_id = response["id"]
    print(f"[Upload] Uploaded successfully! Video ID: {video_id}")

    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        history = json.load(f)

    history["videos"].append({
        "video_id": video_id,
        "niche_id": meta["niche_id"],
        "niche_name": meta["niche_name"],
        "title": meta["title"],
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "views": 0,
    })

    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def main():
    mode = os.environ.get("MODE", "all")
    youtube = get_youtube_client()

    if mode in ("analytics", "all"):
        update_analytics(youtube)
    if mode in ("upload", "all"):
        upload_video(youtube)


if __name__ == "__main__":
    main()
