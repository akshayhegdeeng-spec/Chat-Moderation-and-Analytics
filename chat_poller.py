"""
Poll the YouTube Live Chat API for new messages and hand each one
to a callback function.

YouTube's Live Chat API is poll-based, not a true websocket stream:
each response tells you how long to wait (pollingIntervalMillis) before
asking again.
"""

import time
import os
from dotenv import load_dotenv
from googleapiclient.discovery import build

load_dotenv()

youtube = build("youtube", "v3", developerKey=os.getenv("YOUTUBE_API_KEY"))


def poll_chat(live_chat_id: str, on_message_callback, max_iterations=None):
    next_page_token = None
    iterations = 0

    while True:
        try:
            response = youtube.liveChatMessages().list(
                liveChatId=live_chat_id,
                part="snippet,authorDetails",
                pageToken=next_page_token
            ).execute()
        except Exception as e:
            print(f"[poller] API error, retrying in 10s: {e}")
            time.sleep(10)
            continue

        for item in response.get("items", []):
            display_text = item["snippet"].get("displayMessage")
            if not display_text:
                continue

            message = {
                "author": item["authorDetails"]["displayName"],
                "text": display_text,
                "timestamp": item["snippet"]["publishedAt"],
            }
            on_message_callback(message)

        next_page_token = response.get("nextPageToken")
        wait_seconds = response.get("pollingIntervalMillis", 5000) / 1000
        time.sleep(wait_seconds)

        iterations += 1
        if max_iterations and iterations >= max_iterations:
            break