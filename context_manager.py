from collections import defaultdict
from typing import Dict, List

Message = Dict[str, str]


class ContextManager:
    def __init__(self, max_messages: int = 10):
        self._store: Dict[int, List[Message]] = defaultdict(list)
        self.max_messages = max_messages

    def get(self, user_id: int) -> List[Message]:
        return self._store[user_id]

    def add_user_message(self, user_id: int, text: str):
        self._store[user_id].append({"role": "user", "content": text})
        self._trim(user_id)

    def add_assistant_message(self, user_id: int, text: str):
        self._store[user_id].append({"role": "assistant", "content": text})
        self._trim(user_id)

    def reset(self, user_id: int):
        self._store[user_id] = []

    def reset_last(self, user_id: int, n: int = 1):
        """Удалить последние n сообщений (user/assistant) из истории пользователя."""
        if n <= 0:
            return
        history = self._store[user_id]
        if not history:
            return
        del history[-min(n, len(history)):]

    def _trim(self, user_id: int):
        if len(self._store[user_id]) > self.max_messages:
            self._store[user_id] = self._store[user_id][-self.max_messages:]