"""Read the files that users may edit, with their defaults in ``template/``.

A user file ``data/x.json`` has its default at ``template/data/x.json``. A missing user file is
copied from the template, an existing one is never changed. Json files are also merged when they
are read: a key that the user's file lacks comes from the template.
"""

import json
import os
from pathlib import Path

TEMPLATE_DIR = "template"


def _paths(path, root):
    """(user file, template file) of a path written with ``/`` or kcauto-style ``|``."""
    relative = str(path).replace("|", "/")
    return Path(root) / relative, Path(root) / TEMPLATE_DIR / relative


def user_file_exists(path, root="."):
    """True when the user's file or its template exists."""
    return any(p.is_file() for p in _paths(path, root))


def ensure_user_file(path, root="."):
    """Copy the template to the user's place, only when the user has no such file.

    Args:
        path (str): path relative to the project root, with ``/`` or ``|``.
        root (str | Path, optional): project root. Defaults to the cwd.

    Returns:
        Path: the user's file; it does not exist only when there is no template either.
    """
    user, template = _paths(path, root)
    if not user.exists() and template.is_file():
        user.parent.mkdir(parents=True, exist_ok=True)
        temp = user.with_name(user.name + ".tmp")
        temp.write_bytes(template.read_bytes())
        os.replace(temp, user)
    return user


def merge(user, template):
    """Add the template's missing keys to the user's data, at every level of nested objects.

    The user's value always wins; lists are values and are not merged.
    """
    if not isinstance(user, dict) or not isinstance(template, dict):
        return user
    merged = dict(user)
    for key, value in template.items():
        merged[key] = merge(user[key], value) if key in user else value
    return merged


def load_user_json(path, root="."):
    """Load a user's json file merged over its template (see ``ensure_user_file`` for the args).

    The merge is in memory only: the user's file is not rewritten.

    Raises:
        FileNotFoundError: neither the user's file nor the template exists.
        ValueError: one of the files is not valid json.
    """
    user = ensure_user_file(path, root)
    data = json.loads(user.read_text(encoding="utf-8"))
    template = _paths(path, root)[1]
    if template.is_file():
        data = merge(data, json.loads(template.read_text(encoding="utf-8")))
    return data
