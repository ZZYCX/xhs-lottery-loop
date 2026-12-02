#!/usr/bin/env python3
"""Persistent processed/skipped ledger for the xhs-lottery-loop skill."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

DEFAULT_STATE = Path.cwd() / "xhs-lottery-state.json"


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def clean(value: str) -> str:
    return " ".join(value.split())


def post_key(author: str, title: str) -> str:
    return f"{clean(author)} :: {clean(title)}"


def blank_state(friend: str = "") -> dict[str, Any]:
    return {
        "version": 1,
        "friend": friend,
        "updated_at": now(),
        "processed": {},
    }


def normalize_record(record: dict[str, Any]) -> dict[str, Any]:
    result = dict(record)
    result.setdefault("status", "done")
    result.setdefault("title", "")
    result.setdefault("author", "")
    result.setdefault("processed_at", now())
    return result


def load(path: Path) -> dict[str, Any]:
    if not path.exists():
        return blank_state()
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"state file is not an object: {path}")
    data.setdefault("version", 1)
    data.setdefault("friend", "")
    data.setdefault("processed", {})
    if isinstance(data["processed"], list):
        # Older workflow logs used a list of records. Convert in memory.
        converted: dict[str, Any] = {}
        for record in data["processed"]:
            if not isinstance(record, dict):
                continue
            record = normalize_record(record)
            title = clean(str(record.get("title", "")))
            author = clean(str(record.get("author", "")))
            if not title or not author:
                continue
            converted[post_key(author, title)] = record
        data["processed"] = converted
    if not isinstance(data["processed"], dict):
        raise ValueError("state.processed must be an object or a legacy list")
    return data


def save(path: Path, data: dict[str, Any]) -> None:
    data["updated_at"] = now()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def emit(payload: dict[str, Any], code: int = 0) -> int:
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return code


def analyze_comment(text: str) -> dict[str, Any]:
    text = text.strip()
    han = len(re.findall(r"[\u4e00-\u9fff]", text))
    total = len(text)
    problems: list[str] = []
    warnings: list[str] = []
    if han < 50 or han > 100:
        problems.append(f"汉字数 {han} 不在 50—100 之间")
    if total > 120:
        warnings.append(f"总字符 {total} 偏长，容易被输入框截断")
    fake_experience = [
        "我用过",
        "我买了",
        "我已经买",
        "亲测",
        "已经入手",
        "上次中奖",
        "我中过",
        "我收到了",
    ]
    for phrase in fake_experience:
        if phrase in text:
            warnings.append(f"可能构成虚构个人经历：{phrase}")
    banned_generic = ["求中奖", "抽我抽我", "好运降临好运降临", "许愿许愿"]
    for phrase in banned_generic:
        if phrase in text:
            warnings.append(f"通用抽奖口号，建议换成与帖子相关的内容：{phrase}")
    return {
        "ok": not problems,
        "han": han,
        "total": total,
        "problems": problems,
        "warnings": warnings,
        "text": text,
    }


def cmd_init(args: argparse.Namespace) -> int:
    path = Path(args.state)
    if path.exists():
        data = load(path)
        if args.friend:
            data["friend"] = clean(args.friend)
        save(path, data)
        return emit({"ok": True, "state": str(path), "created": False, "friend": data["friend"]})
    data = blank_state(clean(args.friend))
    save(path, data)
    return emit({"ok": True, "state": str(path), "created": True, "friend": data["friend"]})


def cmd_check(args: argparse.Namespace) -> int:
    path = Path(args.state)
    data = load(path)
    key = post_key(args.author, args.title)
    record = data["processed"].get(key)
    if record is None:
        return emit({"known": False, "key": key, "action": "process"})
    return emit({"known": True, "key": key, "record": record, "action": "skip"})


def cmd_mark(args: argparse.Namespace) -> int:
    path = Path(args.state)
    data = load(path)
    key = post_key(args.author, args.title)
    comment_meta: dict[str, Any] = {}
    if args.comment_text:
        analysis = analyze_comment(args.comment_text)
        comment_meta = {
            "comment_text": analysis["text"],
            "comment_han": analysis["han"],
            "comment_total": analysis["total"],
            "comment_ok": analysis["ok"],
            "comment_warnings": analysis["warnings"],
        }
    record = {
        "title": clean(args.title),
        "author": clean(args.author),
        "status": "done",
        "like": bool(args.like),
        "collect": bool(args.collect),
        "follow": bool(args.follow),
        "comment": bool(args.comment),
        "note": clean(args.note) if args.note else "",
        "deadline": clean(args.deadline) if args.deadline else "",
        "requirements": clean(args.requirements) if args.requirements else "",
        "extra": clean(args.extra) if args.extra else "",
        "processed_at": now(),
    }
    record.update(comment_meta)
    data["processed"][key] = record
    save(path, data)
    return emit({"ok": True, "key": key, "record": record})


def cmd_comment_check(args: argparse.Namespace) -> int:
    return emit(analyze_comment(args.text))


def cmd_skip(args: argparse.Namespace) -> int:
    path = Path(args.state)
    data = load(path)
    key = post_key(args.author, args.title)
    existing = data["processed"].get(key)
    if existing and existing.get("status") == "done":
        return emit({"ok": True, "key": key, "unchanged": True, "record": existing})
    data["processed"][key] = {
        "title": clean(args.title),
        "author": clean(args.author),
        "status": "skipped",
        "reason": clean(args.reason),
        "processed_at": now(),
    }
    save(path, data)
    return emit({"ok": True, "key": key, "record": data["processed"][key]})


def cmd_show(args: argparse.Namespace) -> int:
    data = load(Path(args.state))
    records = list(data["processed"].values())
    done = [r for r in records if r.get("status") == "done"]
    skipped = [r for r in records if r.get("status") == "skipped"]
    return emit(
        {
            "friend": data.get("friend", ""),
            "updated_at": data.get("updated_at"),
            "done": len(done),
            "skipped": len(skipped),
            "records": records,
        }
    )


def cmd_import_legacy(args: argparse.Namespace) -> int:
    target = Path(args.state)
    source = Path(args.source)
    with source.open("r", encoding="utf-8") as handle:
        old = json.load(handle)
    if not isinstance(old, dict):
        raise ValueError("legacy state must be a JSON object")
    target_data = load(target)
    if old.get("friend") and not target_data.get("friend"):
        target_data["friend"] = clean(str(old["friend"]))
    records = old.get("processed", {})
    if isinstance(records, dict):
        records = list(records.values())
    if not isinstance(records, list):
        raise ValueError("legacy processed must be a list or object")
    imported = 0
    for record in records:
        if not isinstance(record, dict):
            continue
        record = normalize_record(record)
        title = clean(str(record.get("title", "")))
        author = clean(str(record.get("author", "")))
        if not title or not author:
            continue
        key = post_key(author, title)
        if key not in target_data["processed"]:
            target_data["processed"][key] = record
            imported += 1
    for record in old.get("skipped", []):
        if not isinstance(record, dict):
            continue
        record = normalize_record(record)
        record["status"] = "skipped"
        title = clean(str(record.get("title", "")))
        author = clean(str(record.get("author", "")))
        if not title or not author:
            continue
        key = post_key(author, title)
        if key not in target_data["processed"]:
            target_data["processed"][key] = record
            imported += 1
    save(target, target_data)
    return emit({"ok": True, "imported": imported, "state": str(target), "source": str(source)})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--state",
        default=str(DEFAULT_STATE),
        help=f"state file (default: {DEFAULT_STATE})",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="create or update the state file")
    init.add_argument("--friend", default="", help="chat friend name")
    init.set_defaults(func=cmd_init)

    check = sub.add_parser("check", help="check whether a post was already handled")
    check.add_argument("--title", required=True)
    check.add_argument("--author", required=True)
    check.set_defaults(func=cmd_check)

    mark = sub.add_parser("mark", help="record a fully handled post")
    mark.add_argument("--title", required=True)
    mark.add_argument("--author", required=True)
    mark.add_argument("--like", action="store_true")
    mark.add_argument("--collect", action="store_true")
    mark.add_argument("--follow", action="store_true")
    mark.add_argument("--comment", action="store_true")
    mark.add_argument("--note", default="")
    mark.add_argument("--deadline", default="", help="draw or deadline date")
    mark.add_argument("--requirements", default="", help="e.g. 4连 / 置顶评论回复 / @好友")
    mark.add_argument("--extra", default="", help="extra actions intentionally not done")
    mark.add_argument("--comment-text", default="", help="posted comment, for audit")
    mark.set_defaults(func=cmd_mark)

    cc = sub.add_parser("comment-check", help="check comment length and fake-experience phrases")
    cc.add_argument("--text", required=True)
    cc.set_defaults(func=cmd_comment_check)

    skip = sub.add_parser("skip", help="record a post that must not be handled")
    skip.add_argument("--title", required=True)
    skip.add_argument("--author", required=True)
    skip.add_argument("--reason", required=True)
    skip.set_defaults(func=cmd_skip)

    show = sub.add_parser("show", help="show counts and records")
    show.set_defaults(func=cmd_show)

    imp = sub.add_parser("import-legacy", help="import the older list-format log")
    imp.add_argument("source", help="path to the legacy JSON file")
    imp.set_defaults(func=cmd_import_legacy)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        return int(args.func(args))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return emit({"ok": False, "error": str(exc)}, 2)


if __name__ == "__main__":
    sys.exit(main())
