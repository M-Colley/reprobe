"""Reading text files that authors wrote with any tool on any system."""

from __future__ import annotations

import yaml

#: What yaml.safe_load raises on a bad file: an impossible date (2023-02-30) is a
#: ValueError and deep nesting a RecursionError.
YAML_ERRORS = (yaml.YAMLError, ValueError, RecursionError)


def text_encoding(head: bytes) -> str:
    """UTF-16 when the text starts with its byte-order mark (PowerShell's
    ``pip freeze > requirements.txt``), else UTF-8 without the mark Notepad adds."""
    return "utf-16" if head[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
