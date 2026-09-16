from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from .actions import LocalJournalSink, apply_plan, load_plan
from .classify import AnthropicClassifier, classify_messages
from .digest import build_digest
from .fixture_source import demo_messages, load_messages
from .rules import load_rules


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mail-triage")
    subparsers = parser.add_subparsers(dest="command", required=True)
    demo = subparsers.add_parser("demo", help="run the credential-free demo")
    demo.add_argument("--state-dir", help="accepted for interface consistency")
    scan = subparsers.add_parser("scan", help="build a non-mutating action plan")
    scan.add_argument("--messages", type=Path, required=True)
    scan.add_argument("--rules", type=Path, required=True)
    scan.add_argument("--state-dir", type=Path, required=True)
    scan.add_argument("--ai", action="store_true")
    scan.add_argument("--config", type=Path)
    scan.add_argument("--consent-provider")
    apply = subparsers.add_parser("apply", help="apply a plan to the local journal")
    apply.add_argument("--plan", type=Path, required=True)
    apply.add_argument("--state-dir", type=Path, required=True)
    apply.add_argument("--confirm", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "demo":
        payload = {
            "mode": "demo",
            "mutated": False,
            "messages": [message.to_dict() for message in demo_messages()],
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0
    if args.command == "scan":
        optional_classifier = None
        if args.ai:
            if args.config is None:
                print("--ai requires --config", file=sys.stderr)
                return 64
            config = json.loads(args.config.read_text(encoding="utf-8"))
            ai_config = config["ai"]
            provider = ai_config["provider"]
            if args.consent_provider != provider:
                print(f"--ai requires --consent-provider {provider}", file=sys.stderr)
                return 64
            if provider != "anthropic":
                print("unsupported AI provider", file=sys.stderr)
                return 64
            try:
                optional_classifier = AnthropicClassifier(
                    model=ai_config["model"],
                    transmitted_fields=tuple(ai_config["transmitted_fields"]),
                    allowed_actions=tuple(ai_config["allowed_actions"]),
                )
            except Exception:  # noqa: BLE001
                # Provider/config exceptions can echo request data. Keep CLI diagnostics generic.
                print(
                    "AI provider request failed; no action plan was produced",
                    file=sys.stderr,
                )
                return 1
        try:
            plan = classify_messages(
                load_messages(args.messages),
                load_rules(args.rules),
                optional_classifier,
            )
        except Exception:
            if optional_classifier is None:
                raise
            print(
                "AI provider request failed; no action plan was produced",
                file=sys.stderr,
            )
            return 1
        payload = {
            "digest": build_digest(plan),
            "mode": "scan",
            "mutated": False,
            "plan": [action.to_dict() for action in plan],
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0
    if args.command == "apply":
        if not args.confirm:
            print("apply requires --confirm", file=sys.stderr)
            return 64
        result = apply_plan(
            load_plan(args.plan),
            args.state_dir,
            LocalJournalSink(args.state_dir / "actions.json"),
        )
        print(
            json.dumps(
                {
                    "mode": "apply",
                    "applied": result.applied,
                    "skipped": result.skipped,
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0
    return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
