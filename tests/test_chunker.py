from pathlib import Path

from rag.chunker import AnsibleChunker
from rag.loader import SourceFile


def test_yaml_is_split_by_task_and_keeps_source_lines() -> None:
    source = SourceFile(
        path=Path("playbook.yml"),
        relative_path="playbooks/playbook.yml",
        content=(
            "- name: Configure web server\n"
            "  hosts: web\n"
            "  tasks:\n"
            "    - name: Install nginx\n"
            "      ansible.builtin.apt:\n"
            "        name: nginx\n"
            "        state: present\n"
            "    - name: Start nginx\n"
            "      ansible.builtin.service:\n"
            "        name: nginx\n"
            "        state: started\n"
        ),
    )

    chunks = AnsibleChunker().chunk(source)

    assert [chunk.task_name for chunk in chunks] == ["Install nginx", "Start nginx"]
    assert chunks[0].source == "playbooks/playbook.yml"
    assert chunks[0].line_start == 4
    assert chunks[0].line_end == 7
    assert "ansible.builtin.apt" in chunks[0].content
    assert chunks[0].chunk_id == AnsibleChunker().chunk(source)[0].chunk_id


def test_inventory_is_split_by_sections() -> None:
    source = SourceFile(
        path=Path("inventory.ini"),
        relative_path="inventory.ini",
        content=(
            "[web]\n"
            "web-01 ansible_host=10.0.0.1\n"
            "\n"
            "[db]\n"
            "db-01 ansible_host=10.0.0.2\n"
        ),
    )

    chunks = AnsibleChunker().chunk(source)

    assert [chunk.task_name for chunk in chunks] == ["web", "db"]
    assert all(chunk.kind == "inventory" for chunk in chunks)
