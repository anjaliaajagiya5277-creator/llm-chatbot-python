"""Small in-memory conversation store for a single-process demo."""

from collections import defaultdict, deque
from threading import RLock


class ConversationMemory:
    def __init__(self, max_messages: int = 20) -> None:
        if max_messages < 2:
            raise ValueError("max_messages must be at least 2")
        self._messages: dict[str, deque[dict[str, str]]] = defaultdict(deque)
        self._max_messages = max_messages
        self._lock = RLock()

    def get(self, session_id: str) -> list[dict[str, str]]:
        with self._lock:
            return list(self._messages[session_id])

    def append_exchange(self, session_id: str, user: str, assistant: str) -> None:
        with self._lock:
            history = self._messages[session_id]
            history.extend(({"role": "user", "content": user}, {"role": "assistant", "content": assistant}))
            while len(history) > self._max_messages:
                history.popleft()

    def reset(self, session_id: str) -> None:
        with self._lock:
            self._messages.pop(session_id, None)
