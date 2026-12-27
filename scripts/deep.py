"""Read-only inventory and opt-in exact-block compaction of WorkBuddy templates."""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

import slim
import lean


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def inventory(ctx):
    rows = {}
    errors = []
    def add(key, text):
        rows[key] = [len(text), digest(text)]
    files = ctx.file_targets()
    base = ctx.bundle / 'resources/templates'
    for path in base.rglob('*'):
        if path.suffix.lower() in ('.md', '.txt', '.tpl', '.prompt', '.jinja', '.j2'):
            files['bundle/' + path.relative_to(ctx.bundle).as_posix()] = path
    known = set(files.values())
    for label, root in [('bundle-extra', ctx.plugin_root), ('market-extra', ctx.market_root),
                        ('cache-all', ctx.cache_root)]:
        if not root.is_dir():
            continue
        for path in root.rglob('*'):
            if path.suffix.lower() not in ('.md', '.txt', '.tpl', '.prompt', '.jinja', '.j2'):
                continue
            rel = path.relative_to(root).as_posix()
            if 'prompt' in rel.lower() or 'fragments/' in rel or path.suffix == '.tpl':
                if label == 'cache-all' or path not in known:
                    files[label + '/' + rel] = path
    for key, path in files.items():
        if path.is_symlink() or not path.is_file():
            errors.append(key)
            continue
        text = slim.read_text(path)
        if text is None:
            errors.append(key)
        else:
            add(key, text)
    targets = ctx.json_targets()
    targets.extend((p.name, p) for p in sorted((ctx.bundle/'cli').glob('product.*.json')))
    names = collections.defaultdict(set)
    primary = set()
    sources = collections.Counter()
    for label, path in targets:
        group = label.split('/')[0]
        try:
            obj = json.loads(path.read_text('utf-8'))
            if not isinstance(obj, dict) or not isinstance(obj.get('prompts', []), list):
                raise ValueError
        except (OSError, ValueError):
            errors.append(label)
            continue
        if 'prompts' not in obj:
            continue
        sources[group] += 1
        for entry in obj['prompts']:
            if not isinstance(entry, dict) or not isinstance(entry.get('name'), str) or not isinstance(entry.get('template'), str):
                errors.append(label)
                continue
            name, body = entry['name'], entry['template']
            if label == 'product.json':
                primary.add(name)
            names[name].add(digest(body))
            # Aggregate identical historical copies without recording conversation IDs.
            key = 'json/' + group + '/' + name
            if group in ('spill','cache') or key in rows:
                key += '/' + digest(body)
            add(key, body)
    return dict(version=ctx.app_version, sources=dict(sources), rows=rows,
                extra=sorted(set(names)-primary), variants=sorted(n for n,v in names.items() if len(v)>1),
                errors=len(errors))


def compare(old, new):
    a, b = old['rows'], new['rows']
    return dict(added=sorted(b.keys()-a.keys()), removed=sorted(a.keys()-b.keys()),
                changed=sorted(k for k in a.keys() & b.keys() if a[k]!=b[k]))


VIS = """<visualizer_examples>
Use inline Visualizer for TCP/IP stacks, heat engines, architecture comparisons, stack vs queue (SVG), quarterly revenue (Chart.js) or simple shapes without a file request. Interleave explanations with diagrams.
</visualizer_examples>"""
RULES = {
    '807be79cfb18e8be5d3627fba072aa85d488fa77830df68883095fd9b5751111': VIS,
    '4d965c897354aa295e2f3813b4b7a1436ef4b38322f568a5d483df25eeb7888f': VIS,
    '6b0d78a65b04ab05b037642bb07815bf83b4b78ec5079d10d9129cf84225b118': """<task_management>
Use TaskCreate, TaskGet, TaskUpdate and TaskList frequently to plan, split complex work and show progress. Mark each task in_progress when starting and completed immediately when finished. Never batch completions.
</task_management>""",
    'c5ad7f83ba85a921a664e7b07525016ae6c151a8ad84f11a395cdb86bd95d0bc': 'Research and verify facts, write, analyze data, visualize and build working software as needed.\n',
    '3f9b531078452f27c2b971e973914ff468107ad25cf36b8fd6f401e6120ee394': '',
    'c0a5dd555efbfd55be705ee1f31638134de4a49493facae9b6079f3bfa6f379b': """<sharing_files>
{{ productName }} shares files only. {{ productName }} puts deliverables in outputs. {{ productName }} must call present_files. For multiple paths {{ productName }} prefers one batch. {{ productName }} gives direct access. {{ productName }} summarizes contents or conclusions briefly. {{ productName }} avoids long postambles.
</sharing_files>""",
    '6458f64228e2618c34d5e297e37cbd790447012c0d592eaa13a2326760fb68c7': """<final_answer_instructions>
Intermediate steps may be hidden. Make the final reply self-contained. Answer every part or flag unresolved items. Summarize key results, relevant command output, inspected paths, changes by file, conclusions, errors, risks and next steps as applicable. Summarize deliverables even after present_files. Prioritize essential details and stay within 50–70 lines.
</final_answer_instructions>""",
}
BLOCK = re.compile(r"^<(?P<tag>visualizer_examples|task_management|sharing_files|final_answer_instructions)>\n.*?^</(?P=tag)>"
                   r"|^Here's what you're good at[^\n]*\n(?:- [^\n]*\n){3}(?=\{%- if)"
                   r"|^- \*\*Everything in between[^\n]+", re.M | re.S)


def compact(text):
    return BLOCK.sub(lambda m: RULES.get(digest(m[0]), m[0]), text)


# Reviewed source templates only. A matching paragraph in a new context is insufficient.
SOURCES = {
    'workbuddy-craft-code-prompt.tpl': 'd36e05cce5ab86719867b14e4a40b29e9018dce84b489e96117d0fbd60f1ed6f',
    'workbuddy-craft-coding-prompt.tpl': 'c09cc47dbe43d9355587036191e3d277b7fe322c1f0bc32018191bb44ceb6ea8',
    'workbuddy-expert-code-prompt.tpl': 'f750753903d7af9207dc1b9b326ba85ca44d69efa029e2ea97825b38f5caa7dc',
    'workbuddy-expert-coding-prompt.tpl': 'eccd59fa9f093b91293faa59e2bec48d7ad1f554ffd2cbb5caefe5aaeae8bbbd',
    'workbuddy-expert-prompt.tpl': '005485937786fe3bf4405f44bd6f557e4105887676b74a92695c6a1070d01560',
    'workbuddy-prompt.tpl': 'fa4e7442297c2a358327a7c44c24eb5fa2b98d50c38d68a192545975a9fd3959',
}


def reviewed(changes):
    return all(SOURCES.get(Path(k).name) == digest(old) for k,(old,_) in changes.items())


def expressions(text, use_lean):
    # The only interpolation that can repeat fewer times is the product label.
    if use_lean:
        text = text.replace('{{ productName }}', '')
    return slim._TAG.findall(text)


def run(args):
    ctx = slim.Ctx(args)
    data = inventory(ctx)
    print(json.dumps({k:v for k,v in data.items() if k!='rows'}, ensure_ascii=False))
    print('Inventory',len(data['rows']))
    if args.previous:
        print(json.dumps(compare(json.loads(Path(args.previous).read_text()),data),ensure_ascii=False))
    if args.snapshot:
        with open(args.snapshot,'x',encoding='utf8') as f:
            json.dump(data,f,ensure_ascii=False,sort_keys=True,indent=2)
    changes = {}
    total = 0
    for key, path in ctx.file_targets().items():
        if not re.fullmatch(r'bundle/resources/templates/workbuddy-[\w-]+\.tpl',key):
            continue
        if path.resolve() != path:
            raise SystemExit('Symlink: '+key)
        old = path.read_text(encoding='utf8')
        new = compact(old)
        if args.lean:
            new = lean.trim(path.name, new)
        if old == new:
            continue
        if slim.extract_vars(old)!=slim.extract_vars(new) or expressions(old,args.lean)!=expressions(new,args.lean):
            raise SystemExit('Template expressions changed: '+key)
        changes[key] = (old,new)
        total += len(old)-len(new)
        print(key,len(old),'->',len(new))
    print('Static characters removed:',total)
    if data['errors']:
        raise SystemExit('Incomplete inventory')
    if not changes:
        return
    engine, errors = slim.compile_all(ctx,{k:v[1] for k,v in changes.items()},None)
    print(engine,errors)
    if errors or '退化' in engine:
        raise SystemExit('Incomplete checks')
    if not args.apply:
        return
    if args.lean:
        approved = all(lean.REVIEWED.get(Path(k).name) == digest(compact(old))
                       and digest(old) in (SOURCES.get(Path(k).name), lean.REVIEWED.get(Path(k).name))
                       for k,(old,_) in changes.items())
    else:
        approved = reviewed(changes)
    if ctx.app_version != '5.13.2' or not approved:
        raise SystemExit('Unreviewed version or template')
    if any(not os.access(ctx.resolve_key(key).parent, os.W_OK) for key in changes):
        raise SystemExit('Template directory is read-only. No changes made.')
    with tempfile.TemporaryDirectory() as tmp:
        for key,(old,new) in changes.items():
            path = ctx.resolve_key(key)
            if path.read_text('utf8') != old:
                raise SystemExit('Source changed: '+key)
            target = Path(tmp)/key
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text(new,'utf8')
        args.profile, args.dry_run = tmp, False
        slim.cmd_apply(args)
        for key,(_,new) in changes.items():
            if ctx.resolve_key(key).read_text('utf8') != new:
                raise SystemExit('Check backup and restore: '+key)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',default=slim.DEFAULT_BUNDLE)
    parser.add_argument('--home',default=slim.DEFAULT_HOME)
    parser.add_argument('--backup-root')
    parser.add_argument('--snapshot')
    parser.add_argument('--previous')
    parser.add_argument('--apply',action='store_true')
    parser.add_argument('--lean',action='store_true',help='Also trim workflow rules on reviewed templates')
    run(parser.parse_args())
