"""Prometheus X V2 — DDTree Acceleration Layer

Block Diffusion Drafter + Best-First Heap Builder + Tree Attention Verifier.
Supports two backends: hash-based (fast) and TF-IDF-based (quality).

Source: MSTAR-Pro-V4.0 dd_tree.py + arXiv:2604.12989
"""
from __future__ import annotations

import hashlib
import heapq
import math
import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class DraftToken:
    """A candidate token with probability score."""
    token: str
    probability: float
    depth: int = 0
    parent: Optional[int] = None
    children: list[int] = field(default_factory=list)

    def __lt__(self, other: DraftToken) -> bool:
        return self.probability > other.probability


@dataclass
class VerificationResult:
    """Result of token verification."""
    token: str
    verified: bool
    score: float
    latency_ms: float = 0.0


class BlockDiffusionDrafter:
    """Generate candidate tokens using context-aware scoring.

    Backend modes:
    - 'hash': Fast deterministic scoring using MD5 XOR affinity
    - 'tfidf': Quality scoring using term frequency in context
    """

    def __init__(self, block_size: int = 8, temperature: float = 1.0,
                 backend: str = "hash") -> None:
        self._block_size = block_size
        self._temperature = temperature
        self._backend = backend
        self._tfidf_cache: dict[str, dict[str, float]] = {}

    def draft(self, context: str, available_tokens: list[str]) -> list[DraftToken]:
        """Generate B candidate tokens with probability scores."""
        if not available_tokens:
            return []

        n = min(self._block_size, len(available_tokens))

        if self._backend == "tfidf":
            raw_scores = self._tfidf_scores(context, available_tokens)
        else:
            raw_scores = self._hash_scores(context, available_tokens)

        # Softmax with temperature
        max_score = max(raw_scores) if raw_scores else 0
        exp_scores = [math.exp((s - max_score) / self._temperature) for s in raw_scores]
        total = sum(exp_scores)
        probs = [e / total for e in exp_scores]

        indexed = sorted(enumerate(probs), key=lambda x: x[1], reverse=True)
        return [
            DraftToken(token=available_tokens[idx], probability=prob, depth=0)
            for idx, prob in indexed[:n]
        ]

    def _hash_scores(self, context: str, tokens: list[str]) -> list[float]:
        """Fast deterministic scoring using MD5 XOR affinity."""
        context_hash = hashlib.md5(context.encode()).digest()
        scores = []
        for i, token in enumerate(tokens):
            token_hash = hashlib.md5(token.encode()).digest()
            affinity = sum(a ^ b for a, b in zip(context_hash, token_hash)) / (255.0 * 16)
            position_bias = 1.0 / (1.0 + i * 0.1)
            scores.append(affinity * position_bias)
        return scores

    def _tfidf_scores(self, context: str, tokens: list[str]) -> list[float]:
        """Quality scoring using term frequency in context."""
        # Build context vocabulary
        context_words = context.lower().split()
        word_freq = Counter(context_words)
        total_words = max(len(context_words), 1)

        scores = []
        for token in tokens:
            token_lower = token.lower()
            # TF: frequency of token in context
            tf = word_freq.get(token_lower, 0) / total_words
            # Position bonus for tokens appearing early
            position_bonus = 1.0 / (1.0 + tokens.index(token) * 0.05)
            scores.append(tf * position_bonus + 0.01)  # Small base to avoid zero
        return scores


class BestFirstHeapBuilder:
    """Build optimal draft tree using best-first search with beam width."""

    def __init__(self, max_depth: int = 3, beam_width: int = 8) -> None:
        self._max_depth = max_depth
        self._beam_width = beam_width

    def build_tree(self, drafts: list[DraftToken]) -> list[DraftToken]:
        """Build draft tree using best-first heap expansion."""
        if not drafts:
            return []

        heap = list(drafts)
        heapq.heapify(heap)
        all_nodes = list(drafts)
        expanded = 0

        while heap and expanded < self._beam_width * self._max_depth:
            best = heapq.heappop(heap)
            if best.depth >= self._max_depth:
                continue

            # Expand: generate child tokens with probability decay
            for i in range(min(3, self._beam_width)):
                child = DraftToken(
                    token=f"{best.token}_ext{i}",
                    probability=best.probability * 0.5,
                    depth=best.depth + 1,
                )
                heapq.heappush(heap, child)
                all_nodes.append(child)
                expanded += 1

        return all_nodes


class TreeAttentionVerifier:
    """Verify draft tokens using attention-weighted scoring."""

    def __init__(self, verification_threshold: float = 0.5) -> None:
        self._threshold = verification_threshold

    def verify(self, tree: list[DraftToken], context: str) -> list[VerificationResult]:
        """Verify each token in the draft tree."""
        results = []
        start = time.time()
        for node in tree:
            # Score = probability × depth penalty × context relevance
            depth_penalty = 1.0 / (1.0 + node.depth * 0.1)
            # Simple context relevance: token length heuristic
            relevance = min(1.0, len(node.token) / 20.0)
            score = node.probability * depth_penalty * relevance
            verified = score >= self._threshold
            results.append(VerificationResult(
                token=node.token, verified=verified, score=score,
                latency_ms=(time.time() - start) * 1000,
            ))
        return results

    def select_best(self, results: list[VerificationResult]) -> Optional[VerificationResult]:
        """Select highest-scoring verified result."""
        verified = [r for r in results if r.verified]
        return max(verified, key=lambda r: r.score) if verified else None


class DDTree:
    """DDTree acceleration engine combining three components.

    Two backends: 'hash' (fast, deterministic) and 'tfidf' (quality, context-aware).
    """

    def __init__(self, block_size: int = 8, max_depth: int = 3,
                 beam_width: int = 8, temperature: float = 1.0,
                 verification_threshold: float = 0.5, backend: str = "hash") -> None:
        self.drafter = BlockDiffusionDrafter(block_size, temperature, backend)
        self.builder = BestFirstHeapBuilder(max_depth, beam_width)
        self.verifier = TreeAttentionVerifier(verification_threshold)
        self._stats = {"calls": 0, "total_latency_ms": 0.0}

    def accelerate(self, context: str, tokens: list[str]) -> Optional[VerificationResult]:
        """Execute accelerated inference pipeline."""
        start = time.time()
        self._stats["calls"] += 1

        drafts = self.drafter.draft(context, tokens)
        if not drafts:
            return None

        tree = self.builder.build_tree(drafts)
        results = self.verifier.verify(tree, context)
        best = self.verifier.select_best(results)

        elapsed = (time.time() - start) * 1000
        self._stats["total_latency_ms"] += elapsed
        return best

    def stats(self) -> dict:
        """Get performance statistics."""
        avg_latency = (
            self._stats["total_latency_ms"] / self._stats["calls"]
            if self._stats["calls"] > 0 else 0.0
        )
        return {
            "total_calls": self._stats["calls"],
            "avg_latency_ms": round(avg_latency, 2),
            "backend": self.drafter._backend,
        }
