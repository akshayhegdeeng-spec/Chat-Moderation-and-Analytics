"""
Step 3a: Simple rate-based spam detection.

If a single author sends more than `max_messages` within `window_seconds`,
flag them as spamming. This is intentionally simple to start -- it's a
good place to add smarter logic later (repeated identical text, known
spam phrases, link detection, etc.).
"""

import time
from collections import defaultdict

_message_history = defaultdict(list)


def is_spam(author: str, text: str, window_seconds: int = 10, max_messages: int = 5) -> bool:
    now = time.time()
    _message_history[author] = [
        t for t in _message_history[author] if now - t < window_seconds
    ]
    _message_history[author].append(now)
    return len(_message_history[author]) > max_messages
