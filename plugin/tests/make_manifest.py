"""Regenerate plugin/templates/tools/MANIFEST.json (tool name, file, version, purpose, sha256).
Run AFTER the last edit to any tool:  python -P make_manifest.py     (--check exits 1 if the manifest is stale)."""
import hashlib, json, os, re, sys

TOOLS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'templates', 'tools'))
OUT = os.path.join(TOOLS, 'MANIFEST.json')

def build():
    tools = []
    for f in sorted(os.listdir(TOOLS)):
        if not f.endswith('.py'): continue
        raw = open(os.path.join(TOOLS, f), 'rb').read(); text = raw.decode('utf-8')
        ver = re.search(r"Kit: (\w+) (\S+)\s+built-from kit (\S+)", text)
        purpose = re.search(r"^\S+\.py - (.+)$", text, re.M)
        tools.append({'name': ver.group(1), 'file': f, 'version': ver.group(2), 'purpose': purpose.group(1).strip() if purpose else '',
                      'sha256': hashlib.sha256(raw).hexdigest()})
    kit = re.search(r"built-from kit (\S+)", open(os.path.join(TOOLS, 'projectroot.py'), encoding='utf-8').read()).group(1)
    return {'manifest': 1, 'built_from_kit': kit, 'tools': tools}

if __name__ == '__main__':
    data = build(); text = json.dumps(data, indent=2, ensure_ascii=True) + '\n'
    if '--check' in sys.argv:
        cur = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
        print('MANIFEST.json is %s' % ('current' if cur == text else 'STALE')); sys.exit(0 if cur == text else 1)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh: fh.write(text)
    print('wrote %s (%d tools)' % (OUT, len(data['tools'])))
