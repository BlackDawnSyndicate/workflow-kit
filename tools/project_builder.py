#!/usr/bin/env python
r"""project_builder.py - stand up a new workflow-kit project from a brief, from the command line (no Claude needed).

A thin, stdlib-only front for the deterministic generator (plugin/generator/build_project.py). The generator does
all the work and all the validation; this tool only finds it, lists the sample briefs, and passes exit codes through.

usage:
  python -P -B tools/project_builder.py list
      list the sample briefs shipped in plugin/tests/samples (with the one-line purpose each records)
  python -P -B tools/project_builder.py build BRIEF.json --out <U> [--git {none,init,commit}] [--dry-run]
      build a project under <U> from BRIEF.json. --dry-run validates and prints the plan, writes nothing.
  python -P -B tools/project_builder.py build --sample minimal-brief --out <U> [--dry-run]
      same, using a sample brief by name (see `list`).

Exit codes are the generator's: 0 built and every self-check passed | 1 a self-check or git step failed |
2 bad input (nothing written) | 3 <U> already holds a workflow-kit project (use the audit skill instead).
Python >= 3.11. Standard library only. Run with -P so no script in the current folder shadows a stdlib module.
"""
import argparse
import json
import os
import subprocess
import sys

KIT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(KIT_ROOT, "plugin")
GENERATOR = os.path.join(PLUGIN, "generator", "build_project.py")
SAMPLES = os.path.join(PLUGIN, "tests", "samples")


def sample_files():
    if not os.path.isdir(SAMPLES):
        return []
    return sorted(f for f in os.listdir(SAMPLES) if f.endswith(".json"))


def purpose(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return "(unreadable)"
    text = data.get("_comment") or data.get("comment") or ""
    return text.split(".")[0].strip() or "(no description)"


def cmd_list(_args):
    files = sample_files()
    if not files:
        print("no sample briefs found under %s" % SAMPLES, file=sys.stderr)
        return 2
    for f in files:
        print("%-40s %s" % (f[:-5], purpose(os.path.join(SAMPLES, f))))
    return 0


def resolve_brief(args):
    if args.brief and args.sample:
        raise SystemExit("give a brief file OR --sample, not both")
    if args.sample:
        name = args.sample if args.sample.endswith(".json") else args.sample + ".json"
        path = os.path.join(SAMPLES, name)
        if not os.path.isfile(path):
            raise SystemExit("no sample named %r (see `list`)" % args.sample)
        return path
    if not args.brief:
        raise SystemExit("give a brief file or --sample NAME")
    if not os.path.isfile(args.brief):
        raise SystemExit("brief not found: %s" % args.brief)
    return os.path.abspath(args.brief)


def cmd_build(args):
    try:
        brief = resolve_brief(args)
    except SystemExit as e:
        print(e.code, file=sys.stderr)
        return 2
    if not os.path.isfile(GENERATOR):
        print("generator not found at %s (is this a full workflow-kit checkout?)" % GENERATOR, file=sys.stderr)
        return 2
    cmd = [sys.executable, "-P", "-B", GENERATOR, brief, "--out", os.path.abspath(args.out),
           "--plugin-root", PLUGIN, "--git", args.git]
    if args.dry_run:
        cmd.append("--dry-run")
    return subprocess.call(cmd)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build a workflow-kit project from a brief.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="list the sample briefs")
    b = sub.add_parser("build", help="build a project from a brief")
    b.add_argument("brief", nargs="?", help="a brief (answers) JSON file")
    b.add_argument("--sample", help="use a shipped sample brief by name instead of a file")
    b.add_argument("--out", required=True, help="the umbrella folder to create (<U>)")
    b.add_argument("--git", choices=("none", "init", "commit"), default="init")
    b.add_argument("--dry-run", action="store_true", help="validate and print the plan; write nothing")
    args = ap.parse_args(argv)
    if args.cmd == "list":
        return cmd_list(args)
    return cmd_build(args)


if __name__ == "__main__":
    sys.exit(main())
