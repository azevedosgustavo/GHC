"""User-approved local skill instructions; scripts run only through command tools."""
import hashlib
import json
import os
import re

import yaml

from .sysTranslations import prompt
from .uiTranslations import t

MAX_SKILL_BYTES = 100 * 1024
SKILL_DATA_MARKER = b"<!-- GHC-SKILL-DATA -->"
MAX_CONFIG_CHARS = 4000
MAX_DESCRIPTION_CHARS = 512
LOAD_SKILL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "load_skill",
        "description": "Load full skill instructions by catalog id.",
        "parameters": {"type": "object", "properties": {
            "id": {"type": "string", "description": "Exact catalog id."}},
            "required": ["id"]},
    },
}


def discover(directory):
    found = []
    root = os.path.join(directory, "SKILL.md")
    if os.path.isfile(root):
        found.append(root)
    with os.scandir(directory) as children:
        for child in children:
            if child.is_dir(follow_symlinks=False):
                path = os.path.join(child.path, "SKILL.md")
                if os.path.isfile(path):
                    found.append(path)
    return sorted(found)


def _inspect_markdown(path):
    path = os.path.abspath(path)
    with open(path, "rb") as f:
        data = f.read(MAX_SKILL_BYTES + 1)
    if len(data) > MAX_SKILL_BYTES:
        raise ValueError(t("skills.error_size_limit"))
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise ValueError(t("skills.error_utf8")) from e
    if not text.strip():
        raise ValueError(t("skills.error_empty"))
    return {"path": path, "digest": hashlib.sha256(data).hexdigest(),
            "name": os.path.basename(os.path.dirname(path)), "text": text}


def inspect_skill(path):
    if os.path.basename(path).lower() != "skill.md":
        raise ValueError(t("skills.error_select_skill_md"))
    return _inspect_markdown(path)


def is_automatic_skill(path, directory):
    path = os.path.normcase(os.path.abspath(path))
    directory = os.path.normcase(os.path.abspath(directory))
    try:
        return os.path.commonpath((path, directory)) == directory
    except ValueError:
        return False


def _automatic_paths(directory):
    try:
        os.stat(directory)
    except FileNotFoundError:
        return []

    def raise_error(error):
        raise error

    paths = []
    for root, dirs, files in os.walk(directory, onerror=raise_error, followlinks=False):
        dirs.sort()
        for name in sorted(files):
            if not name.lower().endswith(".md"):
                continue
            path = os.path.join(root, name)
            try:
                with open(path, "rb") as f:
                    is_data = f.readline(128).strip() == SKILL_DATA_MARKER
            except OSError:
                is_data = False
            if not is_data:
                paths.append(path)
    return paths


def _metadata(skill):
    text = skill["text"]
    lines = text.splitlines()
    metadata = {}
    if lines and lines[0].strip() == "---":
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        header = lines[1:end] if end is not None else lines[1:]
        if any(re.match(r"^(name|description)\s*:", line) for line in header):
            if end is None:
                raise ValueError(t("skills.error_frontmatter_unclosed", path=skill["path"]))
            try:
                metadata = yaml.safe_load("\n".join(header))
            except yaml.YAMLError as e:
                raise ValueError(t("skills.error_frontmatter_invalid_detail", path=skill["path"], error=e)) from e
            if not isinstance(metadata, dict):
                raise ValueError(t("skills.error_frontmatter_invalid", path=skill["path"]))
    filename = os.path.basename(skill["path"])
    default_name = (os.path.basename(os.path.dirname(skill["path"])) if filename.lower() == "skill.md"
                    else os.path.splitext(filename)[0])
    name = metadata.get("name", default_name)
    description = metadata.get("description", prompt("skill_no_description"))
    if not isinstance(name, str) or not name.strip() or not isinstance(description, str) or not description.strip():
        raise ValueError(t("skills.error_name_or_desc_invalid", path=skill["path"]))
    if len(name) > 128:
        raise ValueError(t("skills.error_name_too_long", path=skill["path"]))
    description = " ".join(description.split())
    if len(description) > MAX_DESCRIPTION_CHARS:
        description = description[:MAX_DESCRIPTION_CHARS - 3] + "..."
    return name.strip(), description


def is_system_skill(path):
    name = os.path.basename(path)
    if name.lower() == "skill.md":
        name = os.path.basename(os.path.dirname(path))
    return name.lower().startswith("sys")


def register_skills(entries, directory):
    updated = [dict(entry) for entry in entries]
    known = {os.path.normcase(os.path.abspath(entry["path"])): entry for entry in updated}
    new_skills = []
    for path in _automatic_paths(directory):
        skill = _inspect_markdown(path)
        key = os.path.normcase(skill["path"])
        system = is_system_skill(path)
        if key not in known:
            entry = {"path": skill["path"], "digest": skill["digest"],
                     "enabled": system, "config": ""}
            updated.append(entry)
            known[key] = entry
            if not system:
                new_skills.append(skill["path"])
        elif system:
            known[key].update(digest=skill["digest"], enabled=True)
    return updated, new_skills


def collect_skills(entries, automatic_dir):
    catalog = {}
    candidates = []
    for entry in entries:
        if not entry.get("enabled"):
            continue
        candidates.append((entry["path"], entry))
    for path, entry in candidates:
        try:
            skill = _inspect_markdown(path)
        except (OSError, ValueError) as e:
            raise ValueError(t("skills.error_load_failed", path=path, error=e)) from e
        if entry is not None and skill["digest"] != entry["digest"]:
            raise ValueError(t("skills.error_changed_needs_approval", path=skill["path"]))
        config = entry.get("config", "") if entry is not None else ""
        if not isinstance(config, str) or len(config) > MAX_CONFIG_CHARS:
            raise ValueError(t("skills.error_invalid_params", path=skill["path"]))
        name, description = _metadata(skill)
        identifier = hashlib.sha256(os.fsencode(os.path.normcase(skill["path"]))).hexdigest()
        catalog[identifier] = {"path": skill["path"], "digest": skill["digest"], "name": name,
                               "description": description, "config": config}
    return catalog


def catalog_context(catalog):
    if not catalog:
        return ""
    items = [{"id": key, "name": value["name"], "description": value["description"]}
             for key, value in catalog.items()]
    return prompt("skill_catalog_header", items=json.dumps(items, ensure_ascii=False))


def load_skill(catalog, arguments):
    try:
        args = json.loads(arguments) if arguments else {}
        if not isinstance(args, dict) or set(args) != {"id"} or not isinstance(args["id"], str):
            raise ValueError(prompt("skill_arg_id_only"))
        if args["id"] not in catalog:
            raise ValueError(prompt("skill_not_in_catalog"))
        item = catalog[args["id"]]
        skill = _inspect_markdown(item["path"])
        if skill["digest"] != item["digest"]:
            raise ValueError(prompt("skill_changed_since_discovery"))
        return prompt("skill_instructions", text=skill["text"],
                      directory=os.path.dirname(skill["path"]), config=item["config"])
    except (OSError, ValueError) as e:
        return prompt("skill_load_error", error=e)
