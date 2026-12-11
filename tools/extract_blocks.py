#!/usr/bin/env python3
"""extract_blocks.py - pull fenced code blocks out of a kit component/module so a deploying chat can run them.

usage:  python extract_blocks.py <file.md> --list
        python extract_blocks.py <file.md> --lang bash --index 1 > guard.sh
        python extract_blocks.py <file.md> --lang python --all --outdir ./out

Blocks are numbered per language from 1. Output is written with LF endings, UTF-8. No kit file is modified.
"""
import argparse, re, sys, os

def blocks(text):
    out = []
    for m in re.finditer(r'^```([A-Za-z0-9_+-]*)[ \t]*\n(.*?)^```[ \t]*$', text, re.S | re.M):
        out.append((m.group(1).lower(), m.group(2)))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('file'); ap.add_argument('--lang'); ap.add_argument('--index', type=int, default=1)
    ap.add_argument('--list', action='store_true'); ap.add_argument('--all', action='store_true')
    ap.add_argument('--outdir')
    a = ap.parse_args()
    bs = blocks(open(a.file, encoding='utf-8').read())
    per = {}
    numbered = []
    for lang, body in bs:
        per[lang] = per.get(lang, 0) + 1
        numbered.append((lang, per[lang], body))
    if a.list:
        for lang, n, body in numbered:
            print('%-8s #%d  %3d lines  %s' % (lang or '(none)', n, len(body.splitlines()), (body.strip().splitlines() or [''])[0][:70]))
        return 0
    sel = [(l, n, b) for l, n, b in numbered if (not a.lang or l == a.lang.lower()) and (a.all or n == a.index)]
    if not sel:
        sys.stderr.write('no matching block (use --list)\n'); return 1
    if a.outdir:
        os.makedirs(a.outdir, exist_ok=True)
        for l, n, b in sel:
            ext = {'bash': 'sh', 'sh': 'sh', 'python': 'py', 'powershell': 'ps1'}.get(l, 'txt')
            p = os.path.join(a.outdir, '%s_%d.%s' % (os.path.basename(a.file)[:-3], n, ext))
            open(p, 'w', encoding='utf-8', newline='\n').write(b); print(p)
    else:
        sys.stdout.reconfigure(encoding='utf-8')
        for l, n, b in sel:
            sys.stdout.write(b)
    return 0

if __name__ == '__main__':
    sys.exit(main())
