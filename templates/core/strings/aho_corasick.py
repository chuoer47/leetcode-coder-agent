"""
模板名：AC 自动机
适用场景：
- 多模式串匹配
- 需要在长文本中同时查很多关键词
时间复杂度：
- 构建 O(总字符数)
- 匹配 O(文本长度 + 匹配次数)
"""

from __future__ import annotations

from collections import deque


class ACAutomaton:
    def __init__(self) -> None:
        self.next: list[dict[str, int]] = [{}]
        self.fail = [0]
        self.output: list[list[str]] = [[]]

    def add_word(self, word: str) -> None:
        node = 0
        for ch in word:
            nxt = self.next[node].get(ch)
            if nxt is None:
                nxt = len(self.next)
                self.next[node][ch] = nxt
                self.next.append({})
                self.fail.append(0)
                self.output.append([])
            node = nxt
        self.output[node].append(word)

    def build(self) -> None:
        queue = deque()
        for nxt in self.next[0].values():
            queue.append(nxt)

        while queue:
            node = queue.popleft()
            for ch, nxt in self.next[node].items():
                fail = self.fail[node]
                while fail and ch not in self.next[fail]:
                    fail = self.fail[fail]
                self.fail[nxt] = self.next[fail].get(ch, 0)
                self.output[nxt].extend(self.output[self.fail[nxt]])
                queue.append(nxt)

    def search(self, text: str) -> list[tuple[int, str]]:
        node = 0
        matches: list[tuple[int, str]] = []
        for index, ch in enumerate(text):
            while node and ch not in self.next[node]:
                node = self.fail[node]
            node = self.next[node].get(ch, 0)
            for word in self.output[node]:
                matches.append((index - len(word) + 1, word))
        return matches
