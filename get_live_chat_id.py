"""
Step 1: Given a YouTube video ID (from a live stream URL), find its liveChatId.

Usage:
    python get_live_chat_id.py

Find a video_id by taking any live YouTube stream URL, e.g.:
    https://www.youtube.com/watch?v=ABC123xyz
                                    ^^^^^^^^^^ this part is the video_id
"""

import os
from dotenv import load_dotenv
from googleapiclient.discovery import build

load_dotenv()

youtube = build("youtube", "v3", developerKey=os.getenv("YOUTUBE_API_KEY"))


def get_live_chat_id(video_id: str) -> str:
    response = youtube.videos().list(
        part="liveStreamingDetails,snippet",
        id=video_id
    ).execute()

    items = response.get("items", [])
    if not items:
        raise ValueError(
            f"No video found for id '{video_id}'. Double-check the video ID."
        )

    details = items[0].get("liveStreamingDetails", {})
    live_chat_id = details.get("activeLiveChatId")

    if not live_chat_id:
        raise ValueError(
            "This video has no active live chat right now. "
            "Make sure the stream is currently LIVE (not a past broadcast) "
            "and that chat is enabled."
        )

    title = items[0]["snippet"]["title"]
    print(f"Found live chat for: {title}")
    return live_chat_id


if __name__ == "__main__":
    video_id = input("Paste a live YouTube video ID: ").strip()
    chat_id = get_live_chat_id(video_id)
    print(f"\nliveChatId: {chat_id}")
    print("Copy this into main_pipeline.py or pass the video_id there directly.")
