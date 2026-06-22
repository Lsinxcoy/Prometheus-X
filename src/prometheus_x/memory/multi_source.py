"""Prometheus X — Multi-Source Content Processor

Process multiple input sources (text, code, documents) into memory entries.
Source: joeseesun/qiaomu-anything-to-notebooklm multi-source processing.

Core principle: Transform diverse inputs into structured memory entries.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum


class SourceType(Enum):
    TEXT = "text"
    CODE = "code"
    DOCUMENT = "document"
    CONVERSATION = "conversation"
    URL = "url"


@dataclass
class ProcessedChunk:
    source_type: SourceType
    content: str
    category: str
    importance: float
    tags: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


class MultiSourceProcessor:
    """Process diverse input sources into structured memory entries.

    Extends MnemosyneV3 OME engine (7+1 strategies) with multi-source support.
    Source: joeseesun/qiaomu-anything-to-notebooklm.
    """

    def __init__(self):
        self._source_handlers = {
            SourceType.TEXT: self._process_text,
            SourceType.CODE: self._process_code,
            SourceType.DOCUMENT: self._process_document,
            SourceType.CONVERSATION: self._process_conversation,
            SourceType.URL: self._process_url,
        }

    def process(self, content: str, source_type: SourceType = SourceType.TEXT) -> list[ProcessedChunk]:
        """Process content from any source type into structured chunks."""
        handler = self._source_handlers.get(source_type, self._process_text)
        return handler(content)

    def auto_detect_source(self, content: str) -> SourceType:
        """Auto-detect source type from content patterns."""
        # Code detection
        if re.search(r"def |class |import |from .* import", content):
            return SourceType.CODE
        # URL detection
        if re.search(r"https?://", content):
            return SourceType.URL
        # Conversation detection (multiple speakers)
        if re.search(r"^(User|Assistant|Human|AI):", content, re.MULTILINE):
            return SourceType.CONVERSATION
        # Document detection (headers, sections)
        if re.search(r"^#{1,3}\s", content, re.MULTILINE):
            return SourceType.DOCUMENT
        return SourceType.TEXT

    def _process_text(self, content: str) -> list[ProcessedChunk]:
        """Process plain text into chunks."""
        chunks = []
        # Split by paragraphs
        paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
        for para in paragraphs:
            if len(para) < 10:
                continue
            importance = min(1.0, len(para) / 500.0)  # Longer = more important
            chunks.append(ProcessedChunk(
                source_type=SourceType.TEXT,
                content=para,
                category="fact",
                importance=importance,
                tags=["text", "auto_extracted"],
            ))
        return chunks

    def _process_code(self, content: str) -> list[ProcessedChunk]:
        """Process code into structured chunks."""
        chunks = []
        # Extract functions and classes
        lines = content.split("\n")
        current_block = []
        current_name = ""
        in_block = False

        for line in lines:
            if re.match(r"^(def |class )", line):
                if current_block and current_name:
                    block_code = "\n".join(current_block)
                    chunks.append(ProcessedChunk(
                        source_type=SourceType.CODE,
                        content=block_code,
                        category="skill",
                        importance=0.7,
                        tags=["code", current_name],
                        metadata={"block_name": current_name, "lines": len(current_block)},
                    ))
                current_name = line.split("(")[0].split(":")[0].strip()
                current_block = [line]
                in_block = True
            elif in_block:
                current_block.append(line)
                if line.strip() and not line.startswith(" ") and not line.startswith("\t"):
                    if current_block:
                        block_code = "\n".join(current_block)
                        chunks.append(ProcessedChunk(
                            source_type=SourceType.CODE,
                            content=block_code,
                            category="skill",
                            importance=0.6,
                            tags=["code", current_name],
                        ))
                    current_block = []
                    in_block = False

        # Handle last block
        if current_block and current_name:
            chunks.append(ProcessedChunk(
                source_type=SourceType.CODE,
                content="\n".join(current_block),
                category="skill",
                importance=0.6,
                tags=["code", current_name],
            ))

        return chunks

    def _process_document(self, content: str) -> list[ProcessedChunk]:
        """Process document (markdown) into chunks."""
        chunks = []
        # Split by headers
        sections = re.split(r"^#{1,3}\s+", content, flags=re.MULTILINE)
        for i, section in enumerate(sections):
            if i == 0 and not section.strip():
                continue
            if len(section.strip()) < 10:
                continue
            importance = 0.8 if i == 0 else 0.6  # First section (title) is most important
            chunks.append(ProcessedChunk(
                source_type=SourceType.DOCUMENT,
                content=section.strip(),
                category="fact",
                importance=importance,
                tags=["document", f"section_{i}"],
            ))
        return chunks

    def _process_conversation(self, content: str) -> list[ProcessedChunk]:
        """Process conversation into chunks."""
        chunks = []
        turns = re.split(r"^(User|Assistant|Human|AI):\s*", content, flags=re.MULTILINE)
        for i in range(1, len(turns), 2):
            speaker = turns[i]
            text = turns[i + 1].strip() if i + 1 < len(turns) else ""
            if len(text) < 5:
                continue
            importance = 0.7 if speaker in ("Assistant", "AI") else 0.5
            chunks.append(ProcessedChunk(
                source_type=SourceType.CONVERSATION,
                content=text,
                category="fact",
                importance=importance,
                tags=["conversation", speaker.lower()],
            ))
        return chunks

    def _process_url(self, content: str) -> list[ProcessedChunk]:
        """Process URL (placeholder for web scraping)."""
        return [ProcessedChunk(
            source_type=SourceType.URL,
            content=content,
            category="fact",
            importance=0.5,
            tags=["url"],
        )]
