#!/usr/bin/env python3
"""Generate the nano-workos skill-market catalog from published top-level skills.

Writes catalog/index.json and catalog/skill_market.sql. Only the first-cut
allowlist is scanned, so nested skills (pstack/skills/*, dify/skills/*,
streamline/skills/*, open-code-review/plugins/*) are not listed.

Display fields come from each skill's market.json. Empty fields are filled
from that skill's SKILL.md frontmatter and, when present, 简介.md. An avatar
path is written only when the file exists.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "qiq-mine/hch-skills-hub"

# Issue #10 first-cut listing. Top-level directories only.
LISTED_SKILLS = [
    "agent-relay",
    "ai-native-repo",
    "bms-create-ims",
    "creating-architecture-web-explainers",
    "deeplearning-ai-course-pipeline",
    "deepseek-v4-ascend",
    "dify",
    "dl-ai-lesson",
    "exam4ksb-extract",
    "gerber-pcb-inspect",
    "get-esm-api",
    "motion-showreel",
    "oh-context-mode",
    "oh-marketing-growth",
    "oh-ponytail",
    "oh-ruflo",
    "oh-teamai",
    "open-code-review",
    "pstack",
    "qwen35-ascend-mindie",
    "sg-policy-deploy",
    "streamline",
    "video",
]


def unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def parse_frontmatter(text: str) -> dict:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    lines = text[4:end].splitlines()
    data: dict = {}
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip() or line.lstrip().startswith("#") or line[:1] in " \t":
            index += 1
            continue
        if ":" not in line:
            index += 1
            continue
        key, _, rest = line.partition(":")
        key = key.strip()
        rest = rest.strip()
        if rest in {">", ">-", "|", "|-"}:
            block: list[str] = []
            index += 1
            while index < len(lines) and (
                lines[index].startswith((" ", "\t")) or lines[index].strip() == ""
            ):
                block.append(lines[index].strip())
                index += 1
            data[key] = " ".join(part for part in block if part).strip()
            continue
        if rest == "":
            nested: dict = {}
            index += 1
            while index < len(lines) and lines[index].startswith((" ", "\t")):
                if ":" in lines[index]:
                    nested_key, _, nested_value = lines[index].strip().partition(":")
                    nested[nested_key.strip()] = unquote(nested_value.strip())
                index += 1
            data[key] = nested
            continue
        data[key] = unquote(rest)
        index += 1
    return data


def intro_fields(slug: str) -> tuple[str, str]:
    path = ROOT / slug / "简介.md"
    if not path.is_file():
        return "", ""
    name_zh = ""
    paragraphs: list[str] = []
    current: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            if not name_zh:
                name_zh = line[2:].strip()
            continue
        if not line.strip():
            if current:
                paragraphs.append(" ".join(current))
                current = []
            continue
        stripped = line.strip()
        if stripped.startswith(("- ", "* ")):
            current.append(stripped[2:].strip())
        else:
            current.append(stripped)
    if current:
        paragraphs.append(" ".join(current))
    description_zh = paragraphs[0] if paragraphs else ""
    return name_zh, description_zh


def filled(value: object, fallback: str) -> str:
    if value is None:
        return fallback
    text = str(value).strip()
    return text if text else fallback


def head_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            text=True,
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ""


def load_skill(slug: str) -> dict:
    market_path = ROOT / slug / "market.json"
    if not market_path.is_file():
        raise SystemExit(f"{slug}: missing market.json")
    market = json.loads(market_path.read_text(encoding="utf-8"))
    if market.get("published") is not True:
        raise SystemExit(f"{slug}: market.json is not published: true")

    skill_text = (ROOT / slug / "SKILL.md").read_text(encoding="utf-8")
    frontmatter = parse_frontmatter(skill_text)
    metadata = frontmatter.get("metadata") if isinstance(frontmatter.get("metadata"), dict) else {}
    intro_name, intro_description = intro_fields(slug)

    name = filled(market.get("name"), str(frontmatter.get("name") or ""))
    if name != slug:
        raise SystemExit(f"{slug}: name {name!r} does not match the directory")

    description = filled(market.get("description"), str(frontmatter.get("description") or ""))
    description = " ".join(description.split())
    if not description:
        raise SystemExit(f"{slug}: missing description")

    rankings = market.get("rankings") or ["recommended"]
    if not isinstance(rankings, list) or not all(isinstance(item, str) for item in rankings):
        raise SystemExit(f"{slug}: rankings must be a list of strings")
    if "recommended" not in rankings:
        raise SystemExit(f"{slug}: rankings must include recommended")

    avatar_rel = filled(market.get("avatar"), "")
    avatar = ""
    if avatar_rel:
        avatar_file = ROOT / slug / avatar_rel
        if avatar_file.is_file():
            avatar = f"{slug}/{avatar_rel}"
        # A missing file is omitted rather than referenced.

    author = filled(market.get("author"), str(metadata.get("author") or ""))
    version = filled(market.get("version"), str(metadata.get("version") or ""))

    return {
        "slug": slug,
        "path": slug,
        "name": name,
        "nameZh": filled(market.get("nameZh"), intro_name or str(frontmatter.get("name_zh") or "")),
        "description": description,
        "descriptionZh": filled(market.get("descriptionZh"), intro_description),
        "version": version,
        "author": author,
        "avatar": avatar,
        "category": filled(market.get("category"), ""),
        "rankings": rankings,
        "published": True,
    }


def sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def render_sql(skills: list[dict]) -> str:
    statements = [
        "-- Skill market seed for nano-workos.",
        "-- Generated by scripts/generate_catalog.py.",
        "-- The skill_market_items table is created by nano-workos, not here.",
        "",
    ]
    for skill in skills:
        rankings = json.dumps(skill["rankings"], ensure_ascii=False, separators=(",", ":"))
        values = ", ".join(
            [
                sql_literal(skill["slug"]),
                sql_literal(skill["name"]),
                sql_literal(skill["nameZh"]),
                sql_literal(skill["description"]),
                sql_literal(skill["descriptionZh"]),
                sql_literal(skill["version"]),
                sql_literal(skill["author"]),
                sql_literal(skill["avatar"]),
                sql_literal(skill["category"]),
                sql_literal(rankings),
                sql_literal(SOURCE),
                sql_literal(skill["path"]),
                "TRUE" if skill["published"] else "FALSE",
            ]
        )
        statements.append(
            "INSERT INTO skill_market_items (\n"
            "  slug, name, name_zh, description, description_zh, version, author,\n"
            "  icon_path, category, rankings, source, source_path, published\n"
            ") VALUES (\n"
            f"  {values}\n"
            ")\n"
            "ON CONFLICT (slug) DO UPDATE SET\n"
            "  name = EXCLUDED.name,\n"
            "  name_zh = EXCLUDED.name_zh,\n"
            "  description = EXCLUDED.description,\n"
            "  description_zh = EXCLUDED.description_zh,\n"
            "  version = EXCLUDED.version,\n"
            "  author = EXCLUDED.author,\n"
            "  icon_path = EXCLUDED.icon_path,\n"
            "  category = EXCLUDED.category,\n"
            "  rankings = EXCLUDED.rankings,\n"
            "  source = EXCLUDED.source,\n"
            "  source_path = EXCLUDED.source_path,\n"
            "  published = EXCLUDED.published;"
        )
        statements.append("")
    return "\n".join(statements).rstrip() + "\n"


def main() -> int:
    skills = [load_skill(slug) for slug in LISTED_SKILLS]
    slugs = [skill["slug"] for skill in skills]
    if slugs != LISTED_SKILLS:
        raise SystemExit("catalog slug order drifted from the allowlist")
    if len(slugs) != len(set(slugs)):
        raise SystemExit("duplicate slugs")

    document = {
        "source": SOURCE,
        "commit": head_commit(),
        "skills": skills,
    }
    catalog = ROOT / "catalog"
    catalog.mkdir(parents=True, exist_ok=True)
    index_path = catalog / "index.json"
    sql_path = catalog / "skill_market.sql"
    index_path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    sql_path.write_text(render_sql(skills), encoding="utf-8")
    print(f"wrote {index_path.relative_to(ROOT)} ({len(skills)} skills, commit {document['commit']})")
    print(f"wrote {sql_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
