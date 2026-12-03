import os
import json
import subprocess
from datetime import date
import yt_dlp
import requests
from bs4 import BeautifulSoup

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(SCRIPT_DIR)
SANTA_DIR = os.path.join(BASE_DIR, "santa_call")

REPO_RAW_BASE = "https://raw.githubusercontent.com/Norevio/halloween-prank-data/main"
CDN_BASE = "https://cdn.jsdelivr.net/gh/Norevio/halloween-prank-data@main"

SANTA_PINS = {
    "video_calls": {
        "santa_claus": {
            "name": "Santa Claus",
            "urls": [
                "https://pin.it/5JcE2O64V",
                "https://pin.it/6vvO3eEYX",
                "https://pin.it/4yxdxtosp",
                "https://pin.it/6jQWMPrwa",
                "https://pin.it/6Hz8eeKcy",
                "https://pin.it/2YljRud4A",
            ],
        },
        "jolly_santa": {
            "name": "Jolly Santa",
            "urls": [
                "https://pin.it/5DeZFuCrh",
                "https://pin.it/6SnhDxHbw",
                "https://pin.it/3weiv0Sww",
            ],
        },
        "santa_babe": {
            "name": "Santa Babe",
            "urls": [
                "https://www.pinterest.com/pin/490048003220299386/",
                "https://pin.it/1bn1Rizqs",
                "https://pin.it/23Gr2PayL",
                "https://pin.it/6FucVSHI7",
                "https://pin.it/3yIt84s4F",
            ],
        },
        "santa_dance": {
            "name": "Santa Dance",
            "urls": [
                "https://pin.it/5NIRomfId",
                "https://pin.it/1IKe0siaf",
                "https://pin.it/2yo4t4XWp",
                "https://pin.it/1HMS34NmZ",
            ],
        },
        "santa_hunk": {
            "name": "Santa Hunk",
            "urls": [
                "https://pin.it/5CnHt888v",
                "https://pin.it/7ClK8QNXa",
                "https://pin.it/3aRkIbTf3",
                "https://pin.it/1iSmtbeDg",
                "https://pin.it/3EheExRaC",
                "https://pin.it/2FD0ABfiL",
                "https://pin.it/1vGAlAn5D",
            ],
        },
    },
    "explore": [
        "https://pin.it/3TlPiaJKk",
        "https://pin.it/2ECKRjy73",
        "https://www.pinterest.com/pin/967499932458826189/",
        "https://pin.it/4PAFKwDhr",
        "https://pin.it/2QNZ1P4qX",
        "https://pin.it/598gKr2vx",
        "https://pin.it/2zwYhZIx9",
        "https://pin.it/7DDedsQfz",
        "https://pin.it/kAe1WDLAO",
    ],
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}


def resolve_pinterest_url(url: str) -> str:
    try:
        r = requests.get(url, headers=HEADERS, allow_redirects=True, timeout=15)
        final = r.url.split("?")[0]
        if "/sent/" in final:
            final = final.replace("/sent/", "/")
        if not final.endswith("/"):
            final += "/"
        return final
    except Exception as e:
        print(f"Resolve warning for {url}: {e}")
        return url


def generate_thumbnail(video_path: str, thumb_path: str) -> None:
    cmd = [
        "ffmpeg", "-y", "-ss", "00:00:01", "-i", video_path,
        "-vframes", "1", "-q:v", "2", thumb_path,
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode != 0 or not os.path.exists(thumb_path):
        cmd = [
            "ffmpeg", "-y", "-ss", "00:00:00", "-i", video_path,
            "-vframes", "1", "-q:v", "2", thumb_path,
        ]
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def get_video_duration(file_path: str) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", file_path,
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        return round(float(res.stdout.strip()), 1)
    except Exception:
        return 0.0


def process_item(raw_url: str, target_dir: str, file_prefix: str):
    os.makedirs(target_dir, exist_ok=True)
    resolved_url = resolve_pinterest_url(raw_url)
    video_path = os.path.join(target_dir, f"{file_prefix}.mp4")
    thumb_path = os.path.join(target_dir, f"{file_prefix}_thumb.jpg")
    img_path = os.path.join(target_dir, f"{file_prefix}.jpg")

    if os.path.exists(video_path) and os.path.getsize(video_path) > 1000:
        if not os.path.exists(thumb_path):
            generate_thumbnail(video_path, thumb_path)
        return {
            "type": "video",
            "file_path": video_path,
            "thumb_path": thumb_path,
            "duration": get_video_duration(video_path),
            "source_url": resolved_url,
        }

    print(f"Downloading {file_prefix} from {resolved_url} (raw: {raw_url})...")
    ydl_opts = {
        "format": "best[protocol=https]/bestvideo+bestaudio/best",
        "outtmpl": os.path.join(target_dir, f"{file_prefix}.%(ext)s"),
        "merge_output_format": "mp4",
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([resolved_url])
    except Exception as e:
        print(f"yt-dlp warning for {resolved_url}: {e}")

    actual_video = None
    for ext in ["mp4", "mkv", "webm", "mov"]:
        candidate = os.path.join(target_dir, f"{file_prefix}.{ext}")
        if os.path.exists(candidate) and os.path.getsize(candidate) > 1000:
            actual_video = candidate
            break

    if actual_video:
        if actual_video != video_path:
            subprocess.run(
                ["ffmpeg", "-y", "-i", actual_video, "-c", "copy", video_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            os.remove(actual_video)
        if os.path.exists(img_path):
            os.remove(img_path)
        generate_thumbnail(video_path, thumb_path)
        return {
            "type": "video",
            "file_path": video_path,
            "thumb_path": thumb_path,
            "duration": get_video_duration(video_path),
            "source_url": resolved_url,
        }

    # Check if Pinterest returned a GIF or direct video in page metadata
    try:
        r = requests.get(resolved_url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        og_video = soup.find("meta", property="og:video") or soup.find("meta", property="og:video:url")
        if og_video and og_video.get("content"):
            v_url = og_video["content"]
            resp = requests.get(v_url, headers=HEADERS, timeout=20)
            if resp.ok and len(resp.content) > 1000:
                with open(video_path, "wb") as f:
                    f.write(resp.content)
                generate_thumbnail(video_path, thumb_path)
                return {
                    "type": "video",
                    "file_path": video_path,
                    "thumb_path": thumb_path,
                    "duration": get_video_duration(video_path),
                    "source_url": resolved_url,
                }

        og_img = soup.find("meta", property="og:image")
        if og_img and og_img.get("content"):
            img_url = og_img["content"]
            resp = requests.get(img_url, headers=HEADERS, timeout=15)
            if resp.ok and len(resp.content) > 1000:
                with open(img_path, "wb") as f:
                    f.write(resp.content)
                return {
                    "type": "image",
                    "file_path": img_path,
                    "thumb_path": img_path,
                    "duration": 0.0,
                    "source_url": resolved_url,
                }
    except Exception as e:
        print(f"Fallback fetch error for {resolved_url}: {e}")

    return None


def build_item_json(item_id: str, title: str, res: dict) -> dict:
    rel_media = os.path.relpath(res["file_path"], BASE_DIR).replace(os.sep, "/")
    rel_thumb = os.path.relpath(res["thumb_path"], BASE_DIR).replace(os.sep, "/")
    return {
        "id": item_id,
        "title": title,
        "media_type": res["type"],
        "video_url": f"{REPO_RAW_BASE}/{rel_media}",
        "thumbnail_url": f"{REPO_RAW_BASE}/{rel_thumb}",
        "cdn_video_url": f"{CDN_BASE}/{rel_media}",
        "cdn_thumbnail_url": f"{CDN_BASE}/{rel_thumb}",
        "relative_path": rel_media,
        "relative_thumb_path": rel_thumb,
        "duration": res["duration"],
        "source_url": res["source_url"],
    }


def main():
    today = date.today().isoformat()
    all_data = {
        "version": "1.0.0",
        "last_updated": today,
        "base_url": REPO_RAW_BASE,
        "cdn_base_url": CDN_BASE,
        "video_calls": [],
        "explore": [],
    }

    print("--- SYNCING SANTA CALL VIDEO CALLS ---")
    for cat_id, cat_info in SANTA_PINS["video_calls"].items():
        cat_name = cat_info["name"]
        cat_dir = os.path.join(SANTA_DIR, "videocall", cat_id)
        cat_items = []
        for idx, raw_url in enumerate(cat_info["urls"], start=1):
            prefix = f"{cat_id}_{idx:02d}"
            res = process_item(raw_url, cat_dir, prefix)
            if res:
                cat_items.append(build_item_json(prefix, f"{cat_name} {idx:02d}", res))
            else:
                print(f"FAILED: {prefix} -> {raw_url}")
        all_data["video_calls"].append({
            "category_id": cat_id,
            "category_name": cat_name,
            "count": len(cat_items),
            "items": cat_items,
        })

    print("--- SYNCING SANTA CALL EXPLORE ---")
    explore_dir = os.path.join(SANTA_DIR, "explore")
    explore_items = []
    for idx, raw_url in enumerate(SANTA_PINS["explore"], start=1):
        prefix = f"explore_{idx:02d}"
        res = process_item(raw_url, explore_dir, prefix)
        if res:
            explore_items.append(build_item_json(prefix, f"Explore {idx:02d}", res))
        else:
            print(f"FAILED: {prefix} -> {raw_url}")
    all_data["explore"] = explore_items

    with open(os.path.join(SANTA_DIR, "data.json"), "w", encoding="utf-8") as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)

    with open(os.path.join(SANTA_DIR, "video_calls.json"), "w", encoding="utf-8") as f:
        json.dump({
            "version": all_data["version"],
            "last_updated": all_data["last_updated"],
            "base_url": REPO_RAW_BASE,
            "cdn_base_url": CDN_BASE,
            "categories": all_data["video_calls"],
        }, f, ensure_ascii=False, indent=2)

    with open(os.path.join(SANTA_DIR, "explore.json"), "w", encoding="utf-8") as f:
        json.dump({
            "version": all_data["version"],
            "last_updated": all_data["last_updated"],
            "base_url": REPO_RAW_BASE,
            "cdn_base_url": CDN_BASE,
            "total": len(all_data["explore"]),
            "items": all_data["explore"],
        }, f, ensure_ascii=False, indent=2)

    print("\n[DONE] santa_call/data.json, santa_call/video_calls.json, santa_call/explore.json updated.")


if __name__ == "__main__":
    main()
