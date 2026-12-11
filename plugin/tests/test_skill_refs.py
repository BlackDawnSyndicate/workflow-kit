"""Tests that the skills, the contract and the plugin README agree with the generator.  Run:  python -P -B test_skill_refs.py
(stdlib only; read-only).

Fails when: a skill/the contract/the README references a generator flag that `build_project.py --help` does not list; a
sample file (`samples\\NAME.json`) does not exist; an `init step N` (or, inside the init skill, a bare `step N`) is not a
numbered step of the init skill; a SKILL.md exceeds 200 lines; a skill contains `python -P ` without `-B`."""
import os
import re
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.normpath(os.path.join(HERE, ".."))
KIT = os.path.normpath(os.path.join(PLUGIN, ".."))
GEN = os.path.join(PLUGIN, "generator", "build_project.py")
SKILLS = os.path.join(PLUGIN, "skills")
SAMPLES = os.path.join(HERE, "samples")
INIT = os.path.join(SKILLS, "init", "SKILL.md")
ALLOWED_OTHER_FLAGS = {"--plugin-dir", "--help"}  # flags of other programs the init skill may name (claude CLI, argparse)


def read(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


def skill_files():
    return sorted(os.path.join(SKILLS, d, "SKILL.md") for d in os.listdir(SKILLS)
                  if os.path.isfile(os.path.join(SKILLS, d, "SKILL.md")))


def doc_files():
    return skill_files() + [os.path.join(KIT, "BUILT-PROJECT-CONTRACT.md"), os.path.join(PLUGIN, "README.md")]


def help_flags():
    p = subprocess.run([sys.executable, "-P", "-B", GEN, "--help"], capture_output=True, text=True, encoding="utf-8",
                       env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8"))
    assert p.returncode == 0, p.stderr
    return set(re.findall(r"--[a-z][a-z-]*", p.stdout))


def init_steps():
    return {int(m.group(1)) for m in re.finditer(r"^## (\d+)\.", read(INIT), flags=re.M)}


class SkillRefs(unittest.TestCase):
    def test_generator_flags(self):
        flags = help_flags()
        self.assertTrue({"--out", "--git", "--dry-run", "--plugin-root"} <= flags, flags)
        for path in doc_files():
            for n, line in enumerate(read(path).splitlines(), 1):
                whole = path == INIT  # the init skill: every flag it names; elsewhere only lines naming the generator
                if not (whole or "build_project" in line):
                    continue
                for f in re.findall(r"(?<![\w-])--[a-z][a-z-]*", line):
                    if f in ALLOWED_OTHER_FLAGS and whole:
                        continue
                    self.assertIn(f, flags, "%s:%d names generator flag %s that --help does not list" % (path, n, f))

    def test_sample_files_exist(self):
        for path in doc_files():
            for m in re.finditer(r"samples[\\/]([A-Za-z0-9_.*-]+\.json)", read(path)):
                name = m.group(1)
                if "*" in name:
                    continue
                self.assertTrue(os.path.isfile(os.path.join(SAMPLES, name)), "%s names missing sample %s" % (path, name))

    def test_init_step_refs_defined(self):
        steps = init_steps()
        self.assertEqual(sorted(steps), list(range(1, max(steps) + 1)), "init skill steps must be numbered 1..N")
        files = doc_files()
        for root, _dirs, names in os.walk(PLUGIN):
            if "__pycache__" in root:
                continue
            files += [os.path.join(root, n) for n in names if n.endswith((".md", ".py"))]
        for path in sorted(set(files)):
            if os.path.abspath(path) == os.path.abspath(__file__):
                continue
            for m in re.finditer(r"init\W{0,4}step\s+(\d+)", read(path), flags=re.I):
                self.assertIn(int(m.group(1)), steps, "%s references undefined init step %s" % (path, m.group(1)))
        for m in re.finditer(r"\bstep\s+(\d+)", read(INIT), flags=re.I):
            self.assertIn(int(m.group(1)), steps, "init skill references undefined step %s" % m.group(1))

    def test_skill_size(self):
        for path in skill_files():
            n = len(read(path).splitlines())
            self.assertLessEqual(n, 200, "%s has %d lines (limit 200)" % (path, n))

    def test_python_dash_P_has_dash_B(self):
        for path in skill_files():
            for n, line in enumerate(read(path).splitlines(), 1):
                self.assertIsNone(re.search(r"python -P (?!-B)", line), "%s:%d: `python -P ` without -B" % (path, n))

INTERVIEW = os.path.join(SKILLS, "init", "INTERVIEW.md")
FIELDS = ("**Question:**", "**Why:**", "**Options:**", "**What this means:**", "**Default:**", "**Sets:**")
FILE_RE = re.compile(r"`([A-Za-z0-9_.-]+\.(?:md|py|json|txt|regex|jsonl))`")


def interview_blocks():
    text = read(INTERVIEW)
    parts = re.split(r"^### ((?:Q|C)\d+) .*$", text, flags=re.M)
    return [(parts[i], parts[i + 1]) for i in range(1, len(parts) - 1, 2)]


def known_names():
    """Every file name that exists as a template/tool/generator file or is spelled in one of them (built-project output)."""
    names, blob = set(), []
    for top in ("templates", "generator"):
        for root, _d, files in os.walk(os.path.join(PLUGIN, top)):
            for n in files:
                names.add(n)
                try:
                    blob.append(read(os.path.join(root, n)))
                except (UnicodeDecodeError, OSError):
                    pass
    return names, chr(10).join(blob)


class InterviewDoc(unittest.TestCase):
    def test_interview_exists_and_blocks_complete(self):
        self.assertTrue(os.path.isfile(INTERVIEW), "skills/init/INTERVIEW.md is missing")
        self.assertIn("INTERVIEW.md", read(INIT), "init SKILL.md must tell the builder to read INTERVIEW.md")
        text = read(INTERVIEW)
        for term in ("Glossary", "What you get at the end", "Decision table", "umbrella", "worktree lane", "visitor", "tripwire",
                     "sole writer", "degraded"):
            self.assertIn(term.lower(), text.lower(), "INTERVIEW.md lacks %r" % term)
        blocks = interview_blocks()
        ids = [b[0] for b in blocks]
        self.assertGreaterEqual(len([i for i in ids if i[0] == "Q"]), 14, ids)
        self.assertGreaterEqual(len([i for i in ids if i[0] == "C"]), 4, ids)
        self.assertLessEqual(len(text.splitlines()), 270, "INTERVIEW.md is too long")
        for bid, body in blocks:
            for f in FIELDS:
                self.assertIn(f, body, "%s lacks %s" % (bid, f))
            for f in FIELDS:
                m = re.search(re.escape(f) + r"[ 	]*(.*)", body)
                if f != "**Options:**":
                    self.assertTrue(m and m.group(1).strip(), "%s: %s is empty" % (bid, f))
            rows = [r for r in body.split("**Options:**", 1)[1].split("**What this means:**", 1)[0].splitlines()
                    if r.startswith("|") and not r.startswith("|---") and not r.startswith("| Label")]
            self.assertGreaterEqual(len(rows), 2, "%s needs at least 2 options" % bid)
            for r in rows:
                cells = [c.strip() for c in r.strip().strip("|").split("|")]
                self.assertEqual(len(cells), 2, "%s: option row needs label|description: %r" % (bid, r))
                self.assertTrue(0 < len(cells[0]) and len(cells[0].split()) <= 5, "%s: label over 5 words: %r" % (bid, cells[0]))
                self.assertTrue(0 < len(cells[1]) <= 160, "%s: description %d chars (max 160): %r" % (bid, len(cells[1]), cells[1]))
            wtm = re.search(r"\*\*What this means:\*\*(.*?)\*\*Default:\*\*", body, flags=re.S).group(1)
            self.assertGreaterEqual(len(wtm.split()), 25, "%s: What this means too thin" % bid)

    def test_sets_fields_are_real_answers_keys(self):
        sys.path.insert(0, os.path.join(PLUGIN, "generator"))
        try:
            import kitgen
        finally:
            sys.path.pop(0)
        top, ans = kitgen.TOP_KEYS, set(kitgen.ANSWER_KEYS)
        for bid, body in interview_blocks():
            line = re.search(r"\*\*Sets:\*\*[ 	]*(.*)", body).group(1)
            toks = re.findall(r"`([^`]+)`", line)
            self.assertTrue(toks, "%s: Sets names no field" % bid)
            for t in toks:
                if t.startswith("preauth:"):
                    self.assertIn(t.split(":", 1)[1], kitgen.KIT["preauth_rows"], "%s: bad preauth row %s" % (bid, t))
                elif t.startswith("answers."):
                    self.assertIn(t.split(".", 1)[1], ans, "%s: unknown answers key %s" % (bid, t))
                elif t.startswith("levels."):
                    self.assertIn(t.split(".", 1)[1], kitgen.MODULES, "%s: unknown module %s" % (bid, t))
                else:
                    self.assertIn(t, top, "%s: Sets field %s is not an ANSWERS.json key" % (bid, t))

    def test_described_files_exist(self):
        names, blob = known_names()
        tools = set(os.listdir(os.path.join(PLUGIN, "templates", "tools")))
        for n in tools:
            names.add(n)
        for m in FILE_RE.finditer(read(INTERVIEW)):
            n = m.group(1)
            self.assertTrue(n in names or n in blob, "INTERVIEW.md names `%s`, which no template/tool/generator provides" % n)


if __name__ == "__main__":
    unittest.main(verbosity=1)
