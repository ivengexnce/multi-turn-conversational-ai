import json
import os
import time

try:
    import redis
except ImportError:
    redis = None

class MemoryService:
    def __init__(self):
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self.ttl_seconds = 1800 # 30 minutes TTL
        self.max_message_pairs = 10 # Sliding window

        self.r = None
        self.local_store = {} # Fallback in-memory store if Redis not running

        if redis:
            try:
                self.r = redis.from_url(redis_url, decode_responses=True)
                self.r.ping()
            except Exception as e:
                print(f"[MemoryService] Redis connection failed ({e}). Using in-memory fallback.")
                self.r = None

    def get_history(self, session_id: str):
        if self.r:
            raw = self.r.get(f"session:{session_id}")
            if raw:
                try:
                    return json.loads(raw)
                except Exception:
                    return []
            return []
        else:
            session_data = self.local_store.get(session_id)
            if session_data:
                # Check expiry
                if time.time() > session_data.get("expires_at", 0):
                    del self.local_store[session_id]
                    return []
                return session_data.get("history", [])
            return []

    def append_message_pair(self, session_id: str, user_msg: str, bot_msg: str):
        history = self.get_history(session_id)
        history.append({"user": user_msg, "assistant": bot_msg, "timestamp": int(time.time())})

        # Bounded sliding window: keep last max_message_pairs
        trimmed_history = history[-self.max_message_pairs:]

        if self.r:
            self.r.setex(f"session:{session_id}", self.ttl_seconds, json.dumps(trimmed_history))
        else:
            self.local_store[session_id] = {
                "history": trimmed_history,
                "expires_at": time.time() + self.ttl_seconds
            }

    def clear_session(self, session_id: str):
        if self.r:
            self.r.delete(f"session:{session_id}")
        else:
            self.local_store.pop(session_id, None)

    def get_remaining_ttl(self, session_id: str) -> int:
        if self.r:
            ttl = self.r.ttl(f"session:{session_id}")
            return max(0, ttl) if ttl > 0 else 0
        else:
            session_data = self.local_store.get(session_id)
            if session_data:
                rem = int(session_data.get("expires_at", 0) - time.time())
                return max(0, rem)
            return 0
