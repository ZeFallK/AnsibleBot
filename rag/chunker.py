"""Ansible-aware source chunking with line-level traceability."""

from __future__ import annotations

import hashlib
import re

import yaml
from yaml.nodes import MappingNode, Node, ScalarNode, SequenceNode

from rag.loader import SourceFile
from rag.schemas import DocumentChunk


TASK_LIST_KEYS = frozenset(
    {
        "tasks",
        "pre_tasks",
        "post_tasks",
        "handlers",
        "block",
        "rescue",
        "always",
    }
)
PLAY_LEVEL_KEYS = frozenset(
    {
        "hosts",
        "roles",
        "tasks",
        "pre_tasks",
        "post_tasks",
        "handlers",
        "vars",
        "vars_files",
        "gather_facts",
    }
)
INVENTORY_SECTION = re.compile(r"^\s*\[([^]]+)\]\s*$")


class ChunkingError(ValueError):
    """Raised when a YAML source cannot be parsed into chunks."""


class AnsibleChunker:
    """Split YAML by task nodes and inventories by their sections."""

    def chunk(self, source: SourceFile) -> list[DocumentChunk]:
        if source.suffix == ".ini":
            return self._chunk_inventory(source)
        return self._chunk_yaml(source)

    def _chunk_yaml(self, source: SourceFile) -> list[DocumentChunk]:
        lines = source.content.splitlines(keepends=True)
        try:
            documents = list(yaml.compose_all(source.content, Loader=yaml.BaseLoader))
        except yaml.YAMLError as exc:
            raise ChunkingError(f"Invalid YAML in {source.relative_path}: {exc}") from exc

        nodes: list[MappingNode] = []
        for document in documents:
            if document is None:
                continue
            nodes.extend(self._task_nodes(document))

        chunks: list[DocumentChunk] = []
        seen_ranges: set[tuple[int, int]] = set()
        for node in sorted(nodes, key=lambda item: (item.start_mark.line, item.end_mark.line)):
            start_line, end_line, content = self._node_text(node, lines)
            range_key = (start_line, end_line)
            if range_key in seen_ranges or not content.strip():
                continue
            seen_ranges.add(range_key)
            chunks.append(
                self._build_chunk(
                    source=source,
                    content=content,
                    line_start=start_line,
                    line_end=end_line,
                    task_name=self._task_name(node),
                    kind="task",
                )
            )

        if chunks:
            return chunks

        # Variable files and other valid YAML without tasks remain searchable as one source.
        return [
            self._build_chunk(
                source=source,
                content=source.content.rstrip(),
                line_start=1,
                line_end=max(1, len(lines)),
                task_name=None,
                kind="file",
            )
        ]

    def _task_nodes(self, root: Node) -> list[MappingNode]:
        if isinstance(root, SequenceNode) and self._looks_like_task_file(root):
            return [item for item in root.value if isinstance(item, MappingNode)]

        nodes: list[MappingNode] = []
        if isinstance(root, MappingNode):
            self._walk_mapping(root, nodes)
        elif isinstance(root, SequenceNode):
            for item in root.value:
                if isinstance(item, MappingNode):
                    self._walk_mapping(item, nodes)
        return nodes

    def _walk_mapping(self, node: MappingNode, output: list[MappingNode]) -> None:
        for key_node, value_node in node.value:
            key = self._scalar_value(key_node)
            if key in TASK_LIST_KEYS and isinstance(value_node, SequenceNode):
                for item in value_node.value:
                    if isinstance(item, MappingNode):
                        output.append(item)
                        self._walk_mapping(item, output)
                continue

            if isinstance(value_node, MappingNode):
                self._walk_mapping(value_node, output)

    @staticmethod
    def _looks_like_task_file(root: SequenceNode) -> bool:
        mappings = [item for item in root.value if isinstance(item, MappingNode)]
        if not mappings or len(mappings) != len(root.value):
            return False

        for mapping in mappings:
            keys = {AnsibleChunker._scalar_value(key) for key, _ in mapping.value}
            if keys.intersection(PLAY_LEVEL_KEYS):
                return False
        return True

    @staticmethod
    def _scalar_value(node: Node) -> str | None:
        if isinstance(node, ScalarNode):
            return node.value
        return None

    def _task_name(self, node: MappingNode) -> str | None:
        for key_node, value_node in node.value:
            if self._scalar_value(key_node) == "name":
                return self._scalar_value(value_node)
        return None

    @staticmethod
    def _node_text(node: MappingNode, lines: list[str]) -> tuple[int, int, str]:
        start_index = node.start_mark.line
        end_index = max(start_index + 1, node.end_mark.line)
        end_index = min(end_index, len(lines))
        content = "".join(lines[start_index:end_index]).rstrip()
        return start_index + 1, end_index, content

    def _chunk_inventory(self, source: SourceFile) -> list[DocumentChunk]:
        lines = source.content.splitlines(keepends=True)
        sections: list[tuple[int, str]] = []
        for index, line in enumerate(lines):
            match = INVENTORY_SECTION.match(line.rstrip("\r\n"))
            if match:
                sections.append((index, match.group(1).strip()))

        if not sections:
            return [
                self._build_chunk(
                    source=source,
                    content=source.content.rstrip(),
                    line_start=1,
                    line_end=max(1, len(lines)),
                    task_name=None,
                    kind="inventory",
                )
            ]

        chunks: list[DocumentChunk] = []
        if sections[0][0] > 0:
            preamble = "".join(lines[: sections[0][0]]).rstrip()
            if preamble.strip():
                chunks.append(
                    self._build_chunk(
                        source=source,
                        content=preamble,
                        line_start=1,
                        line_end=sections[0][0],
                        task_name=None,
                        kind="inventory",
                    )
                )

        for position, (start_index, section_name) in enumerate(sections):
            end_index = sections[position + 1][0] if position + 1 < len(sections) else len(lines)
            content = "".join(lines[start_index:end_index]).rstrip()
            if content.strip():
                chunks.append(
                    self._build_chunk(
                        source=source,
                        content=content,
                        line_start=start_index + 1,
                        line_end=end_index,
                        task_name=section_name,
                        kind="inventory",
                    )
                )
        return chunks

    @staticmethod
    def _build_chunk(
        source: SourceFile,
        content: str,
        line_start: int,
        line_end: int,
        task_name: str | None,
        kind: str,
    ) -> DocumentChunk:
        identity = "|".join(
            [source.relative_path, str(line_start), str(line_end), content]
        )
        chunk_id = hashlib.sha256(identity.encode("utf-8")).hexdigest()
        return DocumentChunk(
            chunk_id=chunk_id,
            content=content,
            source=source.relative_path,
            task_name=task_name,
            line_start=line_start,
            line_end=line_end,
            kind=kind,
        )
