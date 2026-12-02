"""Write ci_data.json 'qdata': the game data (QuestieDB Forever, merged with its corrections) for every quest the
guides name and every quest before them in their chains. psdata.DB.quest takes prerequisites, levels and race /
class masks from here, so the route follows the game data rather than BalCon's own order.
Input: /home/claude/qdb_forever.json (questie/questiedb tools/export-forever.lua --include-authored, as JSON)."""
import json, re, glob, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open('/home/claude/qdb_forever.json'))['Quest']
SRC = '/home/claude/ebfks1/balcon_guidlime_horde_forever'


def f(r, i):
    return r[i] if r is not None and i < len(r) else None


def lst(v):
    if v is None:
        return []
    if isinstance(v, dict):
        return [x for _, x in sorted((int(k), x) for k, x in v.items())]
    return [x for x in v if x is not None]


ids = set()
for p in glob.glob(SRC + '/*.lua'):
    ids |= {int(x) for x in re.findall(r'\[Q[ACTS]?(\d+)', open(p, encoding='utf-8').read())}
ids |= {int(x) for x in re.findall(r'Q[ACT](\d+)', open(os.path.join(HERE, 'convert.py'), encoding='utf-8').read())}
todo, out = list(ids), {}
while todo:
    q = todo.pop()
    if q in out or str(q) not in D:
        continue
    r = D[str(q)]
    s, e = f(r, 1) or [], f(r, 2) or []
    out[q] = {'name': f(r, 0), 'min': f(r, 3) or 0, 'lvl': f(r, 4) or 0, 'races': f(r, 5) or 0, 'classes': f(r, 6) or 0,
              'all': lst(f(r, 11)), 'any': lst(f(r, 12)), 'excl': lst(f(r, 15)), 'max': f(r, 31) or 0,
              'start': {'npc': lst(f(s, 0)), 'object': lst(f(s, 1)), 'item': lst(f(s, 2))},
              'finish': {'npc': lst(f(e, 0)), 'object': lst(f(e, 1))},
              'skill': f(r, 17), 'breadcrumbFor': f(r, 26) or 0}
    todo += out[q]['all'] + out[q]['any']
p = os.path.join(HERE, 'ci_data.json')
ci = json.load(open(p))
ci['qdata'] = {str(k): v for k, v in sorted(out.items())}
json.dump(ci, open(p, 'w'), ensure_ascii=False, indent=1)
print(len(out), 'quests')
