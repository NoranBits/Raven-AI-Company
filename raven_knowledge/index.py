"""Five local retrieval routes over canonical records, fused by exact version.

The default vectors are hashed TF-IDF over words and character trigrams. They
match spelling, not meaning; a semantic model can replace them through the
same `fit`/`embed`/`model_id` interface.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import blake2b
from math import log, sqrt
import re
from time import perf_counter_ns

from raven_core.records import digest, fuse_ranked

WORD = re.compile(r"[^\W_]+", re.UNICODE)
CAMEL = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+|[^\W\d_a-zA-Z]+", re.UNICODE)
IDENTIFIER = re.compile(r"[\w./\\-]+", re.UNICODE)
STOP = frozenset("a an and are as at be by can do does for from has have how i if in into is it its of on or "
                 "that the their then there these this to was what when where which who why will with "
                 "you your we our not no s t".split())
ROUTE_DEPTH = 50
# Fixed before evaluation: share of the question's IDF weight one hit must cover.
SUFFICIENT_COVERAGE = 0.5


def tokens(text):
    """Lower-case words, plus the parts of camelCase and snake_case names."""
    out = []
    for word in WORD.findall(text):
        whole = word.lower()
        out.append(whole)
        parts = CAMEL.findall(word)
        if len(parts) > 1:
            out.extend(p.lower() for p in parts)
    return out


def record_text(packet):
    """Everything searchable in one record: names, pseudocode, comments, text."""
    payload = packet["payload"]
    parts = [packet["path"] or packet["anchor"], (packet["source"] or {}).get("symbol") or "",
             payload.get("text") or ""]
    parts += [line[1] for line in payload.get("pseudocode", ())]
    parts += [line[1] for line in payload.get("comments", ())]
    parts += payload.get("top_level_keys") or ()
    return "\n".join(parts)


class HashedTfidf:
    """Deterministic, dependency-free and explicitly not semantic."""

    def __init__(self, dimensions=2 ** 18, keep=256):
        self.dimensions, self.keep, self.idf = dimensions, keep, {}
        self.default_idf = 1.0

    @property
    def model_id(self):
        return f"raven-hashed-tfidf-1:d{self.dimensions}:k{self.keep}:NON_SEMANTIC"

    def _slot(self, feature):
        return int.from_bytes(blake2b(feature.encode("utf-8"), digest_size=8).digest(), "big") % self.dimensions

    def _features(self, text):
        counts = Counter()
        for word, count in Counter(tokens(text)).items():
            if word in STOP:
                continue
            counts[self._slot("w:" + word)] += count
            padded = f"^{word}$"
            for i in range(len(padded) - 2):
                # Trigrams share one word's weight, so spelling cannot outvote words.
                counts[self._slot("g:" + padded[i:i + 3])] += count / (len(padded) - 2)
        return counts

    def fit(self, texts):
        features = [self._features(t) for t in texts]
        frequency = Counter(slot for f in features for slot in f)
        size = len(features)
        self.idf = {slot: log((1 + size) / (1 + n)) + 1 for slot, n in frequency.items()}
        self.default_idf = log(1 + size) + 1
        return [self._weigh(f) for f in features]

    def _weigh(self, features):
        weighted = {s: (1 + log(c) if c > 1 else c) * self.idf.get(s, self.default_idf)
                    for s, c in features.items()}
        kept = sorted(weighted.items(), key=lambda x: (-x[1], x[0]))[:self.keep]
        norm = sqrt(sum(w * w for _, w in kept)) or 1.0
        return {slot: round(w / norm, 6) for slot, w in kept}

    def embed(self, text):
        return self._weigh(self._features(text))


class KnowledgeIndex:
    """In-memory routes over already verified packets of one exact scope."""

    def __init__(self, packets, scope, *, embedder=None, vectors=None, build_vectors=True):
        self.scope = scope
        self.packets = {p["version_id"]: p for p in packets if scope.permits(p)}
        self.order = sorted(self.packets)
        self.by_logical = {self.packets[v]["logical_id"]: v for v in self.order}
        self.texts = [record_text(self.packets[v]) for v in self.order]
        self.embedder = embedder or HashedTfidf()
        self.vectors = None
        self.vector_build_ns = None
        self.slots = defaultdict(list)
        self._build_lexical(self.texts)
        self._build_links()
        if vectors is not None:
            self._set_vectors(vectors)
        elif build_vectors:
            self._fit_vectors()

    def _build_lexical(self, texts):
        self.postings, self.lengths = defaultdict(dict), {}
        self.terms = {}
        for version, text in zip(self.order, texts):
            counts = Counter(t for t in tokens(text) if t not in STOP)
            self.lengths[version] = sum(counts.values())
            self.terms[version] = frozenset(counts)
            for term, count in counts.items():
                self.postings[term][version] = count
        self.average = (sum(self.lengths.values()) / len(self.lengths)) if self.lengths else 1.0

    def _set_vectors(self, vectors):
        if set(vectors) != set(self.order):
            raise ValueError("Stored vectors do not match the records")
        self.vectors = dict(vectors)
        self.slots = defaultdict(list)
        for version, vector in self.vectors.items():
            for slot, weight in vector.items():
                self.slots[slot].append((version, weight))

    def _fit_vectors(self):
        if self.vectors is None:
            started = perf_counter_ns()
            fitted = self.embedder.fit(self.texts)
            self._set_vectors(dict(zip(self.order, fitted)))
            self.vector_build_ns = perf_counter_ns() - started

    def _build_links(self):
        self.neighbors, self.names = defaultdict(set), defaultdict(set)
        self.file_of = {}
        for version in self.order:
            p = self.packets[version]
            for target in [p["parent_id"], *(e["target_logical_id"] for e in p["relations"])]:
                other = self.by_logical.get(target)
                if other:
                    self.neighbors[version].add(other)
                    self.neighbors[other].add(version)
            path, symbol = p["path"] or p["anchor"], (p["source"] or {}).get("symbol")
            for name in {path, path.rsplit("/", 1)[-1], symbol, symbol.rsplit(".", 1)[-1] if symbol else None}:
                if name:
                    self.names[name.lower()].add(version)
            if p["kind"] == "FILE":
                self.file_of[p["path"]] = version

    def term_idf(self, term):
        found = len(self.postings.get(term, ()))
        return log(1 + (len(self.order) - found + 0.5) / (found + 0.5))

    def _ranked(self, scores, depth=ROUTE_DEPTH):
        return [v for v, s in sorted(scores.items(), key=lambda x: (-x[1], x[0])) if s > 0][:depth]

    def exact(self, question):
        found = {}
        words = [w.strip("./\\-").replace("\\", "/") for w in IDENTIFIER.findall(question)]
        for word in words:
            # Ordinary words are not identifiers unless they are the whole question.
            named = any(c in word for c in "_./") or re.search(r"[a-z][A-Z]", word) or len(words) == 1
            if word and named:
                for version in self.names.get(word.lower(), ()):
                    found[version] = max(found.get(version, 0), len(word))
        return self._ranked(found)

    def lexical_scores(self, question):
        scores = Counter()
        for term in {t for t in tokens(question) if t not in STOP}:
            weight = self.term_idf(term)
            for version, count in self.postings.get(term, {}).items():
                length = 1.2 * (0.25 + 0.75 * self.lengths[version] / self.average)
                scores[version] += weight * count * 2.2 / (count + length)
        return scores

    def vector(self, question):
        self._fit_vectors()
        scores = Counter()
        for slot, weight in self.embedder.embed(question).items():
            for version, other in self.slots.get(slot, ()):
                scores[version] += weight * other
        return self._ranked(scores)

    def graph(self, seeds, direct=()):
        """One bounded hop over parent, child and import links.

        INVARIANT: Records with direct evidence get no extra vote here; otherwise
        two weak matches that link to each other outrank one strong match.
        """
        scores, direct = Counter(), set(direct)
        for rank, seed in enumerate(seeds, 1):
            linked = self.neighbors.get(seed, set())
            for other in linked - direct:
                scores[other] += 1 / (rank * (1 + log(len(linked))))
        return self._ranked(scores)

    def hierarchy(self, lexical):
        """Rank files by their descendants' evidence, then list the best parts."""
        grouped = defaultdict(list)
        for version, score in lexical.items():
            path = self.packets[version]["path"]
            if path in self.file_of:
                grouped[path].append((score, version))
        files = {path: sum(sorted((s for s, _ in rows), reverse=True)[:3]) for path, rows in grouped.items()}
        out = []
        for path in sorted(files, key=lambda p: (-files[p], p))[:10]:
            best = [v for _, v in sorted(grouped[path], key=lambda x: (-x[0], x[1]))[:3]]
            out += list(dict.fromkeys([*best, self.file_of[path]]))
        return out[:ROUTE_DEPTH]

    def coverage(self, question, version):
        wanted = {t for t in tokens(question) if t not in STOP}
        total = sum(self.term_idf(t) for t in wanted)
        return sum(self.term_idf(t) for t in wanted & self.terms[version]) / total if total else 0.0

    def search(self, question, *, routes=None):
        """Fused hits plus an explicit sufficiency decision; no generated answer."""
        all_routes = {"exact", "lexical", "vector", "graph", "hierarchy"}
        selected = all_routes if routes is None else set(routes)
        if not selected or not selected <= all_routes:
            raise ValueError("Unknown or empty retrieval route set")
        exact = self.exact(question)
        needs_lexical = bool(selected & {"lexical", "graph", "hierarchy"})
        lexical = self.lexical_scores(question) if needs_lexical else Counter()
        ranked = self._ranked(lexical) if needs_lexical else []
        produced = {}
        if "exact" in selected:
            produced["exact"] = exact
        if "lexical" in selected:
            produced["lexical"] = ranked
        if "vector" in selected:
            produced["vector"] = self.vector(question)
        if "graph" in selected:
            produced["graph"] = self.graph(list(dict.fromkeys([*exact[:5], *ranked[:5]])),
                                           [*exact, *lexical])
        if "hierarchy" in selected:
            produced["hierarchy"] = self.hierarchy(lexical)
        hits = fuse_ranked({n: [self.packets[v] for v in found] for n, found in produced.items()}, self.scope)
        for hit in hits:
            hit["coverage"] = round(self.coverage(question, hit["version_id"]), 4)
            hit["exact"] = hit["version_id"] in exact
        wanted = {t for t in tokens(question) if t not in STOP}
        return {"hits": hits, "absent_terms": sorted(t for t in wanted if t not in self.postings)}

    def fingerprint(self):
        return digest([self.embedder.model_id, self.order])


def sufficient(hits):
    """BOUNDARY: a wording heuristic, not proof that a hit answers the question."""
    return any(h["exact"] or h["coverage"] >= SUFFICIENT_COVERAGE for h in hits[:5])
