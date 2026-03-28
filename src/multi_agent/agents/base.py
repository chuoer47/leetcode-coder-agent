from __future__ import annotations

from ..llm import BaseLLMBackend


class BaseAgent:
    def __init__(self, backend: BaseLLMBackend, temperature: float = 0.2):
        self.backend = backend
        self.temperature = temperature
