"""Place search: trie for prefixes, linear scan as a fallback."""
from .structures import Trie


class PlaceIndex:
    def __init__(self, pois):
        self.pois = pois
        self.trie = Trie()
        for i, p in enumerate(pois):
            for word in f"{p['n']} {p['c']}".split():
                self.trie.insert(word, i)

    def search(self, text, limit=10):
        words = text.lower().split()
        if not words:
            return []
        hits = self.trie.starts_with(words[0])
        for w in words[1:]:
            hits &= self.trie.starts_with(w)
        if not hits:
            hits = {i for i, p in enumerate(self.pois)
                    if text.lower() in p["n"].lower()}
        ranked = sorted(hits, key=lambda i: (self.pois[i]["n"].lower(), i))
        return [self.pois[i] for i in ranked[:limit]]
