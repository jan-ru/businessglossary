"""``python -m businessglossary validate|export|pdf``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from businessglossary.export import to_json, to_jsonld
from businessglossary.lookup import DATA_DIR
from businessglossary.markdown import to_markdown
from businessglossary.model import load_glossary
from businessglossary.validate import validate

JSON_EXPORTERS = {"json": to_json, "jsonld": to_jsonld}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="businessglossary")
    parser.add_argument(
        "--dir", type=Path, default=DATA_DIR, help="directory of scheme YAML files (default: the packaged glossary)"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate", help="check the glossary; exit 1 on any problem")
    export = sub.add_parser("export", help="write the glossary as JSON, SKOS JSON-LD or Markdown")
    export.add_argument("--format", choices=[*JSON_EXPORTERS, "markdown"], default="json")
    export.add_argument("--scheme", help="the scheme to render (required for markdown, which is one scheme per file)")
    export.add_argument(
        "--no-title", action="store_true", help="markdown: leave out the scheme's heading and description, to embed it"
    )
    export.add_argument("--out", type=Path, help="output file (default: stdout)")
    pdf = sub.add_parser("pdf", help="write the release PDF for a tag (needs businessglossary[pdf])")
    pdf.add_argument("--release", required=True, help="the release tag, e.g. v0.1.3")
    pdf.add_argument("--out", type=Path, help="output file (default: businessglossary-<tag>.pdf)")
    pdf.add_argument("--repo", type=Path, default=Path("."), help="the git checkout to read the tags from")
    return parser


def _pdf(args: argparse.Namespace) -> int:
    try:
        from businessglossary.pdf import build
        from businessglossary.pdf.history import HistoryError
    except ModuleNotFoundError as e:
        if (e.name or "").split(".")[0] != "reportlab":
            raise
        print("error: the pdf command needs reportlab: pip install 'businessglossary[pdf]'", file=sys.stderr)
        return 1
    out = args.out or Path(f"businessglossary-{args.release}.pdf")
    try:
        print(build(args.release, out, args.repo))
    except (HistoryError, OSError, RuntimeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.command == "pdf":
        return _pdf(args)
    if args.command == "export" and (args.format == "markdown") != (args.scheme is not None):
        parser.error("--scheme is required with --format markdown, and only allowed with it")
    if args.command == "export" and args.no_title and args.format != "markdown":
        parser.error("--no-title is only allowed with --format markdown")
    schemes = load_glossary(args.dir)
    problems = validate(schemes)
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1
    if args.command == "validate":
        n = sum(len(s.concepts) for s in schemes)
        print(f"ok: {n} concepts in {len(schemes)} schemes")
        return 0
    if args.format == "markdown":
        try:
            text = to_markdown(schemes, args.scheme, title=not args.no_title)
        except KeyError as e:
            parser.error(e.args[0])
    else:
        text = json.dumps(JSON_EXPORTERS[args.format](schemes), indent=2, ensure_ascii=False) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
