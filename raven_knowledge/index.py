"""Five local retrieval routes over canonical records, fused by exact version.

The default vectors are hashed TF-IDF over words and character trigrams. They
match spelling, not meaning; a semantic model can replace them through the
same `fit`/`embed`/`model_id` interface.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import blake2b, sha256
from math import isfinite, log, sqrt
from pathlib import Path
import re
from time import perf_counter_ns

from raven_core.records import ReadScope, digest, fuse_ranked, verify_packet

WORD = re.compile(r"[^\W_]+", re.UNICODE)
CAMEL = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+|[^\W\d_a-zA-Z]+", re.UNICODE)
IDENTIFIER = re.compile(r"[\w./\\-]+", re.UNICODE)
STOP = frozenset("a an and are as at be by can do does for from has have how i if in into is it its of on or "
                 "that the their then there these this to was what when where which who why will with "
                 "you your we our not no s t".split())
ROUTE_DEPTH = 50
# Fixed before evaluation: share of the question's IDF weight one hit must cover.
SUFFICIENT_COVERAGE = 0.5
SEMANTIC_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
SEMANTIC_MODEL_REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
SEMANTIC_MODEL_SHA256 = "eaa086f0ffee582aeb45b36e34cdd1fe2d6de2bef61f8a559a1bbc9bd955917b"
SEMANTIC_DIMENSIONS = 384
# BOUNDARY: frozen paraphrases score at least 0.449; unrelated fixture queries peaked at 0.094.
SEMANTIC_MIN_SIMILARITY = 0.4
SEMANTIC_CHUNK_OVERLAP = 16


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
             payload.get("text") or "", payload.get("search_text") or ""]
    parts += [line[1] for line in payload.get("pseudocode", ())]
    parts += [line[1] for line in payload.get("comments", ())]
    parts += payload.get("top_level_keys") or ()
    return "\n".join(parts)


class HashedTfidf:
    """Deterministic, dependency-free and explicitly not semantic."""

    semantic = False
    dense = False
    incremental = False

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

    def fit_query_weights(self, texts):
        """Fit only corpus IDF statistics, without building document vectors."""
        features = [self._features(text) for text in texts]
        frequency = Counter(slot for feature in features for slot in feature)
        size = len(features)
        self.idf = {slot: log((1 + size) / (1 + count)) + 1 for slot, count in frequency.items()}
        self.default_idf = log(1 + size) + 1

    def query_state(self):
        """Return fitted query weights required to replay vector search."""
        return {"schema_version": 1, "model_id": self.model_id,
                "default_idf": self.default_idf,
                "idf": [[slot, self.idf[slot]] for slot in sorted(self.idf)]}

    def restore_query_state(self, state):
        """Restore validated query weights without fitting document vectors."""
        if (not isinstance(state, dict) or state.get("schema_version") != 1
                or state.get("model_id") != self.model_id or type(state.get("default_idf")) not in (int, float)
                or not isfinite(state["default_idf"]) or state["default_idf"] <= 0
                or not isinstance(state.get("idf"), list)):
            raise ValueError("Invalid hashed TF-IDF query state")
        restored, previous = {}, -1
        for pair in state["idf"]:
            if (not isinstance(pair, list) or len(pair) != 2 or type(pair[0]) is not int
                    or pair[0] <= previous or not 0 <= pair[0] < self.dimensions
                    or type(pair[1]) not in (int, float) or not isfinite(pair[1]) or pair[1] <= 0):
                raise ValueError("Invalid hashed TF-IDF query weights")
            restored[pair[0]] = float(pair[1])
            previous = pair[0]
        self.idf = restored
        self.default_idf = float(state["default_idf"])

    def _weigh(self, features):
        weighted = {s: (1 + log(c) if c > 1 else c) * self.idf.get(s, self.default_idf)
                    for s, c in features.items()}
        kept = sorted(weighted.items(), key=lambda x: (-x[1], x[0]))[:self.keep]
        norm = sqrt(sum(w * w for _, w in kept)) or 1.0
        return {slot: round(w / norm, 6) for slot, w in kept}

    def embed(self, text):
        return self._weigh(self._features(text))


class SentenceTransformerEmbedder:
    """CPU-only MiniLM inference with overlapping long-record chunks and max-score pooling."""

    semantic = True
    dense = True
    multi_vector = True
    incremental = True
    dimensions = SEMANTIC_DIMENSIONS
    minimum_similarity = SEMANTIC_MIN_SIMILARITY

    def __init__(self, model_path, *, revision=SEMANTIC_MODEL_REVISION, batch_size=16):
        path = Path(model_path)
        if not path.is_dir() or path.name != revision:
            raise ValueError("A local snapshot directory with the pinned model revision is required")
        weights = path / "model.safetensors"
        if not weights.is_file():
            raise ValueError("Pinned local model weights are missing")
        hasher = sha256()
        with weights.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                hasher.update(chunk)
        if hasher.hexdigest() != SEMANTIC_MODEL_SHA256:
            raise ValueError("Pinned local model weight hash does not match")
        if type(batch_size) is not int or not 1 <= batch_size <= 64:
            raise ValueError("batch_size must be an integer from 1 through 64")

        from sentence_transformers import SentenceTransformer

        self.batch_size = batch_size
        self.documents_embedded = 0
        self.embedding_chunks = 0
        self.queries_embedded = 0
        self.embedding_time_ns = 0
        self.model = SentenceTransformer(str(path.resolve()), device="cpu", local_files_only=True)
        actual_dimensions = self.model.get_embedding_dimension()
        if actual_dimensions != self.dimensions:
            raise ValueError(f"Expected {self.dimensions} dimensions, got {actual_dimensions}")
        self.max_sequence_length = self.model.max_seq_length
        if type(self.max_sequence_length) is not int or self.max_sequence_length <= 2:
            raise ValueError("Pinned model has an invalid maximum sequence length")
        self.chunk_tokenizer = self._untruncated_tokenizer(self.model.tokenizer)
        self.model_id = (
            f"{SEMANTIC_MODEL_NAME}@{revision}:d{self.dimensions}:"
            f"chunk{self.max_sequence_length}-overlap{SEMANTIC_CHUNK_OVERLAP}-untruncated-v2:l2"
        )

    def _text_chunks(self, text):
        tokenizer = self.chunk_tokenizer
        parts = text.splitlines()
        context = "\n".join(part for part in parts[:2] if part.strip())
        body = "\n".join(parts[2:]) if len(parts) > 2 else text
        context_ids = self._token_ids(tokenizer, context) if context else []
        body_ids = self._token_ids(tokenizer, body)
        max_content = self.max_sequence_length - tokenizer.num_special_tokens_to_add(is_pair=False)
        body_limit = max_content - len(context_ids)
        if body_limit <= SEMANTIC_CHUNK_OVERLAP:
            context, context_ids = "", []
            body = text
            body_ids = self._token_ids(tokenizer, body)
            body_limit = max_content
        if len(context_ids) + len(body_ids) <= max_content:
            return [text]
        step = body_limit - SEMANTIC_CHUNK_OVERLAP
        if step <= 0:
            raise ValueError("Model sequence length is too small for overlapping chunks")
        chunks = []
        for start in range(0, len(body_ids), step):
            ids = context_ids + body_ids[start:start + body_limit]
            chunk = tokenizer.decode(ids, skip_special_tokens=True)
            if chunk.strip():
                chunks.append(chunk)
        return chunks

    @staticmethod
    def _untruncated_tokenizer(tokenizer):
        """Clone the backend so chunk extraction never inherits model-side truncation."""
        backend = getattr(tokenizer, "backend_tokenizer", tokenizer)
        from tokenizers import Tokenizer

        clone = Tokenizer.from_str(backend.to_str())
        clone.no_truncation()
        return clone

    @staticmethod
    def _token_ids(tokenizer, text):
        backend = getattr(tokenizer, "backend_tokenizer", tokenizer)
        encoded = backend.encode(text, add_special_tokens=False)
        return encoded.ids if hasattr(encoded, "ids") else encoded

    def _vector(self, row):
        values = row.tolist() if hasattr(row, "tolist") else list(row)
        if len(values) != self.dimensions:
            raise ValueError(f"Expected {self.dimensions} dimensions, got {len(values)}")
        vector = [float(value) for value in values]
        if not all(isfinite(value) for value in vector):
            raise ValueError("Embedding contains a non-finite value")
        norm = sqrt(sum(value * value for value in vector))
        if norm == 0:
            raise ValueError("Embedding has zero magnitude")
        return {index: value / norm for index, value in enumerate(vector)}

    def _encode(self, texts, *, query):
        if not texts:
            return []
        if any(not isinstance(text, str) or not text.strip() for text in texts):
            raise ValueError("Embedding texts must be non-empty strings")
        chunks_by_text = [self._text_chunks(text) for text in texts]
        chunks = [chunk for group in chunks_by_text for chunk in group]
        started = perf_counter_ns()
        rows = self.model.encode(
            chunks,
            batch_size=self.batch_size,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )
        self.embedding_time_ns += perf_counter_ns() - started
        if len(rows) != len(chunks):
            raise ValueError("Embedding result count does not match input count")
        if query:
            self.queries_embedded += len(texts)
        else:
            self.documents_embedded += len(texts)
        self.embedding_chunks += len(chunks)
        vectors = [self._vector(row) for row in rows]
        result, offset = [], 0
        for group in chunks_by_text:
            count = len(group)
            encoded = vectors[offset:offset + count]
            offset += count
            if query:
                averaged = {
                    dimension: sum(vector[dimension] for vector in encoded) / count
                    for dimension in range(self.dimensions)
                }
                result.append(self._vector(list(averaged.values())))
            else:
                result.append(tuple(encoded))
        return result

    def fit(self, texts):
        return self._encode(texts, query=False)

    def embed(self, text):
        return self._encode([text], query=True)[0]


class KnowledgeIndex:
    """In-memory routes over already verified packets of one exact scope."""

    def __init__(self, packets, scope, *, embedder=None, vectors=None, build_vectors=True):
        self.scope = scope
        self.packets = {p["version_id"]: p for p in packets if scope.permits(p)}
        self.order = sorted(self.packets)
        self.by_logical = {self.packets[v]["logical_id"]: v for v in self.order}
        self.texts = [record_text(self.packets[v]) for v in self.order]
        self.embedder = embedder or HashedTfidf()
        self.model_fingerprint = self._model_fingerprint(self.embedder)
        self.vectors = None
        self.vector_build_ns = None
        self.slots = defaultdict(list)
        self._build_lexical(self.texts)
        self._build_links()
        if vectors is not None:
            self._set_vectors(vectors)
        elif build_vectors:
            self._fit_vectors()

    @staticmethod
    def _model_fingerprint(embedder):
        # Cross-revision reuse is a contract, never inferred from model_id or class metadata.
        if getattr(embedder, "corpus_invariant_incremental", None) is not True:
            return None
        fingerprint = getattr(embedder, "derivation_fingerprint", None)
        if not isinstance(fingerprint, str) or not fingerprint.strip():
            return None
        return digest([type(embedder).__module__, type(embedder).__qualname__, fingerprint])

    @staticmethod
    def _verified_refresh_packets(packets, scope):
        """Validate complete target input and reject duplicate identities before embedding."""
        verified = []
        versions, logical_ids = set(), set()
        for packet in packets:
            try:
                record = verify_packet(packet)
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("Refresh contains an invalid canonical packet") from exc
            canonical = record.to_json()
            if not scope.permits(canonical):
                continue
            if record.version_id in versions:
                raise ValueError("Refresh contains a duplicate target version")
            if record.logical_id in logical_ids:
                raise ValueError("Refresh contains conflicting target logical identities")
            versions.add(record.version_id)
            logical_ids.add(record.logical_id)
            verified.append(canonical)
        return verified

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
        if getattr(self.embedder, "dense", False):
            expected_slots = set(range(self.embedder.dimensions))
            for embedding in vectors.values():
                candidates = embedding if getattr(self.embedder, "multi_vector", False) else (embedding,)
                if not candidates or any(not isinstance(vector, dict) or set(vector) != expected_slots
                                         for vector in candidates):
                    raise ValueError(f"Stored semantic vectors must have {self.embedder.dimensions} dimensions")
        self.vectors = dict(vectors)
        self.slots = defaultdict(list)
        for version, vector in self.vectors.items():
            chunks = vector if getattr(self.embedder, "multi_vector", False) else (vector,)
            for chunk_index, chunk in enumerate(chunks):
                for slot, weight in chunk.items():
                    self.slots[slot].append((version, chunk_index, weight))

    def _fit_vectors(self):
        if self.vectors is None:
            started = perf_counter_ns()
            fitted = self.embedder.fit(self.texts)
            self._set_vectors(dict(zip(self.order, fitted)))
            self.vector_build_ns = perf_counter_ns() - started

    def _build_links(self):
        self.neighbors, self.names = defaultdict(set), defaultdict(set)
        self.anchors = defaultdict(set)
        self.file_of = {}
        for version in self.order:
            p = self.packets[version]
            for target in [p["parent_id"], *(e["target_logical_id"] for e in p["relations"])]:
                other = self.by_logical.get(target)
                if other:
                    self.neighbors[version].add(other)
                    self.neighbors[other].add(version)
            path, symbol = p["path"] or p["anchor"], (p["source"] or {}).get("symbol")
            self.anchors[p["anchor"]].add(version)
            search_names = p["payload"].get("search_names") or ()
            if not isinstance(search_names, (list, tuple)):
                search_names = ()
            names = {path, path.rsplit("/", 1)[-1], symbol,
                     symbol.rsplit(".", 1)[-1] if symbol else None,
                     *(name for name in search_names if isinstance(name, str))}
            for name in names:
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
        # Canonical anchors are case-sensitive opaque identifiers, not tokenized names.
        identifier = question  # Preserve opaque identifier whitespace.
        found = {version: len(identifier) + 1 for version in self.anchors.get(identifier, ())}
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
        identifier = question.strip()
        if re.fullmatch(r"\w+", identifier, re.UNICODE) and len(CAMEL.findall(identifier)) > 1:
            query_terms = {identifier.lower()}
        else:
            query_terms = {t for t in tokens(question) if t not in STOP}
        for term in query_terms:
            weight = self.term_idf(term)
            for version, count in self.postings.get(term, {}).items():
                length = 1.2 * (0.25 + 0.75 * self.lengths[version] / self.average)
                scores[version] += weight * count * 2.2 / (count + length)
        return scores

    def vector_scores(self, question):
        self._fit_vectors()
        scores = Counter()
        query = self.embedder.embed(question)
        if getattr(self.embedder, "multi_vector", False):
            chunk_scores = Counter()
            for slot, weight in query.items():
                for version, chunk_index, other in self.slots.get(slot, ()):
                    chunk_scores[(version, chunk_index)] += weight * other
            for (version, _), score in chunk_scores.items():
                scores[version] = max(scores[version], score)
        else:
            for slot, weight in query.items():
                for version, _, other in self.slots.get(slot, ()):
                    scores[version] += weight * other
        return scores

    def vector(self, question):
        return self._ranked(self.vector_scores(question))

    def refresh(self, packets, *, target_scope=None, embedder=None):
        """Build a target index, reusing only vectors whose derivation inputs match."""
        packets = list(packets)
        if target_scope is None:
            if (not any(self.scope.permits(packet) for packet in packets)
                    and any(packet.get("project") == self.scope.project
                            and packet.get("workspace") == self.scope.workspace
                            and packet.get("revision") != self.scope.revision for packet in packets)):
                raise ValueError("Cross-revision refresh requires an explicit target ReadScope")
            target_scope = self.scope
        if not isinstance(target_scope, ReadScope):
            raise ValueError("Refresh requires an explicit ReadScope")
        if (target_scope.project != self.scope.project
                or target_scope.workspace != self.scope.workspace):
            raise ValueError("Refresh target must remain in the same project and workspace")
        if target_scope == self.scope and embedder is None:
            permitted = [packet for packet in packets if self.scope.permits(packet)]
            if not getattr(self.embedder, "incremental", False):
                fresh = (HashedTfidf(dimensions=self.embedder.dimensions, keep=self.embedder.keep)
                         if isinstance(self.embedder, HashedTfidf) else self.embedder)
                return KnowledgeIndex(
                    permitted, self.scope, embedder=fresh, build_vectors=self.vectors is not None,
                )
            if self.vectors is None:
                return KnowledgeIndex(permitted, self.scope, embedder=self.embedder, build_vectors=False)
            packet_by_version = {packet["version_id"]: packet for packet in permitted}
            if packet_by_version == self.packets:
                return self
            started = perf_counter_ns()
            reusable = {version: self.vectors[version]
                        for version in packet_by_version if version in self.vectors}
            missing = [version for version in sorted(packet_by_version) if version not in reusable]
            encoded = (self.embedder.fit([record_text(packet_by_version[version]) for version in missing])
                       if missing else [])
            if len(encoded) != len(missing):
                raise ValueError("Incremental embedding count does not match new records")
            reusable.update(zip(missing, encoded))
            refreshed = KnowledgeIndex(permitted, self.scope, embedder=self.embedder, vectors=reusable)
            refreshed.vector_build_ns = perf_counter_ns() - started
            return refreshed
        cross_revision = target_scope.revision != self.scope.revision
        target_embedder = embedder
        if target_embedder is None:
            if cross_revision and getattr(self.embedder, "incremental", False):
                try:
                    target_embedder = deepcopy(self.embedder)
                except Exception as exc:
                    raise ValueError("Cross-revision refresh needs an independent embedder") from exc
            elif isinstance(self.embedder, HashedTfidf):
                target_embedder = HashedTfidf(dimensions=self.embedder.dimensions, keep=self.embedder.keep)
            else:
                target_embedder = self.embedder
        if cross_revision and target_embedder is self.embedder:
            raise ValueError("Cross-revision refresh cannot share mutable embedder state")

        old_packets = None
        if cross_revision:
            packets = self._verified_refresh_packets(packets, target_scope)
            old_packets = self._verified_refresh_packets(self.packets.values(), self.scope)
            if len(old_packets) != len(self.packets):
                raise ValueError("Existing index contains conflicting canonical identities")
            if any(version != packet["version_id"] for version, packet in self.packets.items()):
                raise ValueError("Existing index packet keys do not match canonical versions")
        permitted = [packet for packet in packets if target_scope.permits(packet)]
        incremental = bool(getattr(target_embedder, "incremental", False))
        if not incremental or self.vectors is None:
            return KnowledgeIndex(
                permitted, target_scope, embedder=target_embedder,
                build_vectors=self.vectors is not None,
            )

        started = perf_counter_ns()
        packet_by_version = {packet["version_id"]: packet for packet in permitted}
        if target_scope == self.scope and target_embedder is self.embedder \
                and packet_by_version == self.packets:
            return self

        same_model = ((not cross_revision and target_embedder is self.embedder)
                      or (cross_revision and self.model_fingerprint is not None
                          and self.model_fingerprint == self._model_fingerprint(target_embedder)))
        reusable = {}
        if same_model and getattr(self.embedder, "incremental", False):
            if not cross_revision:
                reusable = {version: self.vectors[version]
                            for version in packet_by_version if version in self.vectors}
            else:
                old_by_logical = {packet["logical_id"]: packet for packet in old_packets}
                for version, packet in packet_by_version.items():
                    previous = old_by_logical.get(packet["logical_id"])
                    if previous is None:
                        continue
                    if record_text(previous) != record_text(packet):
                        continue
                    old_source, new_source = previous.get("source"), packet.get("source")
                    if (old_source is None) != (new_source is None):
                        continue
                    if old_source is not None:
                        old_hash = old_source.get("content_sha256") if isinstance(old_source, dict) else None
                        new_hash = new_source.get("content_sha256") if isinstance(new_source, dict) else None
                        if not old_hash or old_hash != new_hash:
                            continue
                    reusable[version] = deepcopy(self.vectors[previous["version_id"]])

        missing = [version for version in sorted(packet_by_version) if version not in reusable]
        encoded = (target_embedder.fit([record_text(packet_by_version[version]) for version in missing])
                   if missing else [])
        if len(encoded) != len(missing):
            raise ValueError("Incremental embedding count does not match target records")
        reusable.update(zip(missing, encoded))
        refreshed = KnowledgeIndex(permitted, target_scope, embedder=target_embedder, vectors=reusable)
        refreshed.vector_build_ns = perf_counter_ns() - started
        return refreshed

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
            vector_scores = self.vector_scores(question)
            produced["vector"] = self._ranked(vector_scores)
        if "graph" in selected:
            produced["graph"] = self.graph(list(dict.fromkeys([*exact[:5], *ranked[:5]])),
                                           [*exact, *lexical])
        if "hierarchy" in selected:
            produced["hierarchy"] = self.hierarchy(lexical)
        hits = fuse_ranked({n: [self.packets[v] for v in found] for n, found in produced.items()}, self.scope)
        for hit in hits:
            hit["coverage"] = round(self.coverage(question, hit["version_id"]), 4)
            hit["exact"] = hit["version_id"] in exact
            if "vector" in selected:
                hit["vector_score"] = round(vector_scores.get(hit["version_id"], 0.0), 6)
                if getattr(self.embedder, "semantic", False):
                    hit["semantic_similarity"] = hit["vector_score"]
        wanted = {t for t in tokens(question) if t not in STOP}
        return {"hits": hits, "absent_terms": sorted(t for t in wanted if t not in self.postings)}

    def fingerprint(self):
        return digest([self.embedder.model_id, getattr(self.embedder, "dimensions", None), self.order])

    def legacy_fingerprint(self):
        return digest([self.embedder.model_id, self.order])


def sufficient(hits, *, minimum_semantic_similarity=None):
    """BOUNDARY: a wording heuristic, not proof that a hit answers the question."""
    return any(
        h["exact"] or h["coverage"] >= SUFFICIENT_COVERAGE
        or (minimum_semantic_similarity is not None
            and h.get("semantic_similarity", 0.0) >= minimum_semantic_similarity)
        for h in hits[:5]
    )
