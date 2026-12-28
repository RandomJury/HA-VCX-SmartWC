"""Guards for the project's main promises: local only, and English first."""

import ast
import json
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).parent.parent / "custom_components" / "vcx_smartwc"
SOURCES = sorted(ROOT.rglob("*.py"))
CHINESE = re.compile(r"[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]")

# Anything not listed here fails, so new dependencies need a deliberate review.
ALLOWED_IMPORTS = {
    "asyncio",
    "bleak",
    "bleak_retry_connector",
    "collections",
    "dataclasses",
    "datetime",
    "enum",
    "homeassistant",
    "logging",
    "typing",
    "voluptuous",
}
FORBIDDEN_HOMEASSISTANT = (
    "aiohttp_client",
    "httpx_client",
    "components.http",
    "components.mqtt",
    "components.webhook",
    "components.cloud",
)
FORBIDDEN_NAMES = {
    "eval",
    "exec",
    "compile",
    "open",
    "print",
    "__import__",
    "open_connection",
    "create_connection",
    "create_subprocess_exec",
    "create_subprocess_shell",
}


@pytest.mark.parametrize("path", SOURCES, ids=lambda path: path.name)
def test_source_is_local_only(path: Path) -> None:
    text = path.read_text("utf-8")
    assert "://" not in text
    for node in ast.walk(ast.parse(text)):
        modules: list[str] = []
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            modules = [f"{node.module}.{alias.name}" for alias in node.names]
        for module in modules:
            assert module.split(".")[0] in ALLOWED_IMPORTS, module
            assert not any(bad in module for bad in FORBIDDEN_HOMEASSISTANT), module
        name = getattr(node, "id", None) or getattr(node, "attr", None)
        assert name not in FORBIDDEN_NAMES, name


def test_nothing_extra_is_installed() -> None:
    manifest = json.loads((ROOT / "manifest.json").read_text("utf-8"))
    assert manifest["requirements"] == []
    assert manifest["iot_class"].startswith("local_")


def test_chinese_only_appears_in_the_chinese_translation() -> None:
    for path in ROOT.rglob("*"):
        if path.suffix in {".py", ".json", ".yaml"} and path.name != "zh-Hans.json":
            assert not CHINESE.search(path.read_text("utf-8")), path


def _shape(value: object) -> object:
    """Keep keys and placeholders, drop the wording."""
    if isinstance(value, dict):
        return {key: _shape(item) for key, item in value.items()}
    return sorted(re.findall(r"{\w+}", str(value)))


def test_translations_match() -> None:
    english, chinese = (
        json.loads((ROOT / "translations" / f"{lang}.json").read_text("utf-8"))
        for lang in ("en", "zh-Hans")
    )
    assert _shape(english) == _shape(chinese)
