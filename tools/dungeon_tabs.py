# Dungeon guides (1.0.8): each dungeon run leaves the leveling guide for a guide of its own, which Nood's
# setup addon offers in a new Polestar tab once the character reaches the dungeon's level.
#   dungeon guide = prerequisite chains the leveling guide never does (Test of Faith ... for the Scarlet
#                   Monastery) -> the dungeon's quests at their givers -> the way to the entrance -> the run
#                   (BalCon's steps inside) -> the hand-ins after it (taken out of the leveling guides).
#   leveling guide = the questing route, without the run and its hand-ins; it goes on while the tab is open.
import re
from convert import T, db

STAR = re.compile(r'★\s*(.+?)\s+—\s+(?:약\s*)?Lv')
STAR_EN = re.compile(r'^\*\s*(.+?)\s+—\s+(?:about\s*)?Lv')
LEVELS = re.compile(r'권장\s*Lv\s*(\d+)(?:\.\d+)?(?:\s*~\s*(\d+))?')
LV = re.compile(r'—\s*(?:약\s*)?Lv\s*(\d+)')
INSIDE_T = ('complete', 'kill', 'collect', 'interact', 'accept', 'turnin')
WORK_T = ('complete', 'kill', 'collect', 'interact')
TRAVEL_T = ('goto', 'fly', 'hearth')


def text_of(v):
    return (v.en, v.ko) if isinstance(v, T) else (v, v)


def star_info(st):
    """(en, ko, full ko text) from a step's ★ line."""
    texts = []
    if st.get('note'):
        texts.append(text_of(st['note']))
    for g in st['goals']:
        if g['t'] == 'note':
            texts.append(text_of(g['text']))
        elif g.get('note'):
            texts.append(text_of(g['note']))
    for en, ko in texts:
        me, mk = STAR_EN.search((en or '').strip()), STAR.search(ko or '')
        if me or mk:
            return (me.group(1) if me else mk.group(1)), (mk.group(1) if mk else me.group(1)), (ko or en or '')
    return None


def _placed(rec):
    return bool(rec) and ';' in rec  # a record with a map and coordinates; a bare name lives inside an instance


def _bare(rec):
    return bool(rec) and ';' not in rec  # a known record with no place: it lives inside an instance


def _obj_inside(o):
    """True when an objective's targets are known and only inside an instance (none unknown, none outdoors)."""
    t, i = o[0], o[1]
    if t == 1:
        return _bare(db.n.get(i))
    if t == 2:
        it = db.item(i)
        srcs = [db.n.get(n) for n, _ in (it[1] if it else [])] + \
               [db.o.get(abs(x[0] if isinstance(x, tuple) else x)) for x in (it[2] if it and len(it) > 2 else [])]
        return bool(srcs) and all(_bare(r) for r in srcs)
    if t == 3:
        return _bare(db.o.get(i))
    return False


def _goal_inside(g):
    if 'map' in g:
        return False
    q = db.quest(g.get('quest')) if g.get('quest') else None
    if g['t'] in ('accept', 'turnin'):
        if 'item' in g:
            return _obj_inside((2, g['item'], 1))  # a quest item that drops only inside
        if 'npc' in g:
            return _bare(db.n.get(g['npc']))
        if 'object' in g:
            return _bare(db.o.get(g['object']))
        return True  # no giver at all: given inside
    if not q or not q['objs']:
        return False
    objs = q['objs']
    if g.get('obj'):  # one objective of a split quest
        k = g['obj'] - 1
        objs = objs[k:k + 1] or objs
    return all(_obj_inside(o) for o in objs)


def _obj_out(o):
    """True when an objective's target is placed outdoors."""
    t, i = o[0], o[1]
    if t == 1:
        return _placed(db.n.get(i))
    if t == 2:
        it = db.item(i)
        return bool(it) and (any(_placed(db.n.get(n)) for n, _ in it[1]) or any(_placed(db.o.get(abs(x[0] if isinstance(x, tuple) else x))) for x in it[2]))
    if t == 3:
        return _placed(db.o.get(i))
    return False


def _goal_out(g):
    """Clearly done outdoors: a place on the map, a giver standing outside, or targets that spawn outside."""
    if 'map' in g:
        return True
    if g['t'] in ('accept', 'turnin'):
        if 'npc' in g:
            return _placed(db.n.get(g['npc']))
        if 'object' in g:
            return _placed(db.o.get(g['object']))
        return False
    q = db.quest(g.get('quest')) if g.get('quest') else None
    return bool(q and q['objs']) and all(_obj_out(o) for o in q['objs'])


def _work(st):
    return [g for g in st['goals'] if g['t'] != 'note']


def weak_inside(st):
    """Could be inside a dungeon: no place on the map, no giver outside, no targets that spawn only outside,
    and not just an item that starts a quest."""
    work = _work(st)
    if not work or any(g['t'] not in INSIDE_T for g in work):
        return False
    if any(('map' in g) or _goal_out(g) for g in work):
        return False
    return not all(g['t'] == 'accept' and 'item' in g and not _goal_inside(g) for g in work)


def strong_inside(st):
    """Surely inside: some goal's giver or targets exist only inside an instance."""
    return weak_inside(st) and any(_goal_inside(g) for g in _work(st))


def inside(st):
    return not st.get('along') and strong_inside(st)


def clusters(steps, h, end):
    """The runs of a dungeon section: stretches of could-be-inside steps (along steps and up to two travel or
    level steps in between allowed) holding at least one surely-inside step. -> list of the inside indices."""
    out, k = [], h
    while k < end:
        if not (weak_inside(steps[k]) and not steps[k].get('along')) and not (steps[k].get('along') and strong_inside(steps[k])):
            k += 1
            continue
        run, j, gap = [], k, []
        while j < end:
            st = steps[j]
            if weak_inside(st) or (st.get('along') and run):
                run.extend(gap)
                gap = []
                run.append(j)
            elif run and len(gap) < 2 and (travel(st) or all(x['t'] == 'level' for x in _work(st))):
                gap.append(j)
            else:
                break
            j += 1
        if any(strong_inside(steps[x]) for x in run):
            out.extend(x for x in run if not steps[x].get('along') and weak_inside(steps[x]))
        k = max(j, k + 1)
    return out


def travel(st):
    work = [g for g in st['goals'] if g['t'] != 'note']
    return bool(work) and not st.get('along') and not st.get('when') and all(g['t'] in TRAVEL_T for g in work)


EN_NAME = {'성난불길 협곡': 'Ragefire Chasm', '로데론의 폐허': 'Ruins of Lordaeron', '통곡의 동굴': 'Wailing Caverns',
           '그림자송곳니 성채': 'Shadowfang Keep', '검은심연의 나락': 'Blackfathom Deeps',
           '발굴 현장: 저습지': 'Excavation Site: Wetlands', '달라란': 'City of Dalaran', '가시덩굴 우리': 'Razorfen Kraul',
           '붉은십자군 수도원': 'Scarlet Monastery', '울다만': 'Uldaman', '줄파락': "Zul'Farrak", '마라우돈': 'Maraudon',
           '아탈학카르 신전': 'Sunken Temple', '검은바위 나락': 'Blackrock Depths', '검은바위 첨탑 하층': 'Blackrock Spire',
           '검은바위 첨탑': 'Blackrock Spire', '스트라솔름': 'Stratholme', '가시덩굴 구릉': 'Razorfen Downs',
           '가라앉은 도시': 'The Drowned City'}

DUNGEONS = []  # in route order: {slug, en, ko, title_ko, min, max, steps, quests, inside}
OWNER = {}  # quest -> the dungeon whose run worked it or picked it up inside (the latest one)


def slugify(en, n):
    s = re.sub(r'[^a-z0-9]+', '-', en.lower()).strip('-')
    return 'dungeon-%02d-%s' % (n, s)


# the level the tab is offered at, where the author's own runs differ from BalCon's recommendation
OFFER = {'Ruins of Lordaeron': 16, 'Wailing Caverns': 18, 'Shadowfang Keep': 22, 'Blackfathom Deeps': 24}
EXTRA = {'Scarlet Monastery': [1160]}  # dungeon quests BalCon leaves out whose chains Nood's tab does (Test of Faith...)


def _levels(full, fallback):
    m = LEVELS.search(full)
    if m:
        return int(m.group(1)), int(m.group(2) or m.group(1))
    m = LV.search(full)
    return (int(m.group(1)),) * 2 if m else (fallback, fallback)


def apply(g, log):
    """Take the runs (and the hand-ins of quests worked in earlier runs) out of leveling guide g."""
    steps = g.steps
    heads = [k for k, st in enumerate(steps) if star_info(st)]
    starts = {}  # index of a section's first inside step -> dungeon
    take = set()  # indices that go to a dungeon guide
    for h_i, h in enumerate(heads):
        end = heads[h_i + 1] if h_i + 1 < len(heads) else len(steps)
        ins = clusters(steps, h, end)
        if not ins:
            continue
        en, ko, full = star_info(steps[h])
        ko_title, en_title = ko.strip(), en.strip()
        ko = re.sub(r'\s*\(.*?\)\s*$', '', ko).strip()
        en = EN_NAME.get(ko, re.sub(r'\s*\(.*?\)\s*$', '', en).strip())
        lo, hi = _levels(full, g.min)
        if en in OFFER:
            hi = max(hi, OFFER[en] + 1)
            lo = OFFER[en]
        qs = {x['quest'] for k in ins for x in steps[k]['goals'] if 'quest' in x}
        # the section's pick-ups of those quests (the "take these inside" step, a giver at the door): with the run
        picks = [k for k in range(h, end) if k not in ins
                 and [x for x in steps[k]['goals'] if x['t'] != 'note']
                 and all(x['t'] == 'accept' and x.get('quest') in qs for x in steps[k]['goals'] if x['t'] != 'note')]
        pq = qs | {x['quest'] for k in picks for x in steps[k]['goals'] if x['t'] == 'accept'}
        picks += [k for k in range(h, end) if k not in ins and k not in picks and steps[k].get('along')
                  and [x for x in steps[k]['goals'] if x['t'] != 'note']
                  and all(x.get('quest') in pq for x in steps[k]['goals'] if x['t'] != 'note')]
        lead, k = [], ins[0] - 1
        while k >= h and (k in picks or travel(steps[k]) or all(x['t'] == 'level' for x in steps[k]['goals'] if x['t'] != 'note')) \
                and (k in picks or not steps[k].get('along')) and len([x for x in lead if x not in picks]) < 4:
            lead.insert(0, k)
            k -= 1
        idx = sorted(set(lead + ins + picks))
        n = len(DUNGEONS) + 1
        d = {'slug': slugify(en, n), 'en': en, 'ko': ko, 'title_ko': ko_title, 'title_en': en_title, 'min': lo, 'max': hi,
             'stem': g.stem, 'zone': g.zone, 'idx': idx,
             'inside': {x['quest'] for k in ins + picks for x in steps[k]['goals'] if x['t'] == 'accept'},
             'quests': {x['quest'] for k in ins for x in steps[k]['goals'] if 'quest' in x}
                       | (set(EXTRA.get(en, [])) if not any(x['en'] == en for x in DUNGEONS) else set()),
             'steps': []}
        DUNGEONS.append(d)
        starts[ins[0]] = d
        take.update(idx)
        log.append('%s: %s (Lv%d-%d): %d steps inside, %d on the way -> %s' % (g.stem, en, lo, hi, len(ins), len(lead), d['slug']))
    out, carry = [], []
    for k, st in enumerate(steps):
        if k in starts:
            d = starts[k]
            for q in d['quests']:
                OWNER[q] = d
        if k in take:
            d = next(x for x in DUNGEONS if k in x.get('idx', ()) and x['stem'] == g.stem)
            s2 = dict(st)
            # a pick-up inside the dungeon (no giver, no place) must wait for the player there: not optional in its tab,
            # or the tab passes it at once and every later step of that quest with it (the player never had the quest)
            s2['goals'] = [dict(x, optional=None) if x['t'] == 'accept' and x.get('optional')
                           and not any(key in x for key in ('npc', 'object', 'item', 'map')) else x for x in s2['goals']]
            if s2.get('along'):  # an along pick-up of the run's quests: a plain step in the dungeon guide
                s2.pop('along', None)
                s2.pop('until', None)
            if s2.get('label'):
                carry.append(s2.pop('label'))
            d['steps'].append(s2)
            continue
        # the hand-ins (and leftover objectives) of quests a run took go to that dungeon's guide
        if not st.get('along'):
            moved = [x for x in st['goals'] if x.get('quest') in OWNER and x['t'] in ('turnin',) + WORK_T]
            if moved:
                byd = {}
                for x in moved:
                    byd.setdefault(OWNER[x['quest']]['slug'], (OWNER[x['quest']], []))[1].append(x)
                for d, xs in byd.values():
                    ns = dict(st, goals=xs)
                    ns.pop('label', None)
                    ns['when'] = [w for w in (st.get('when') or []) if not (w.get('k') == 'complete' and w.get('q') in d['quests'])] or None
                    d['steps'].append(ns)
                    log.append('%s: %s -> %s' % (g.stem, [(x['t'], x['quest']) for x in xs], d['slug']))
                rest = [x for x in st['goals'] if x not in moved]
                if not [x for x in rest if x['t'] != 'note']:
                    if st.get('label'):
                        carry.append(st['label'])
                    continue
                st = dict(st, goals=rest)
        if carry and not st.get('label') and not st.get('along'):
            st = dict(st, label=carry.pop())
        out.append(st)
    if carry:  # labels left at the end: the last steps that can hold one
        for k in range(len(out) - 1, -1, -1):
            if not carry:
                break
            if not out[k].get('label') and not out[k].get('along'):
                out[k] = dict(out[k], label=carry.pop())
    g.steps = out


def _giver(q, end='start'):
    r = db.quest(q)
    if not r:
        return None
    for s in r[end]:
        if isinstance(s, int) and s > 0 and db.n.get(s):
            return ('npc', s)
        if isinstance(s, int) and s < 0:
            return ('object', -s)
    return None


def finish(guides, log):
    """After every leveling guide: the dungeon guides' prerequisite chains and pick-ups."""
    main_accepts = {x['quest'] for g in guides for st in g.steps for x in st['goals'] if x['t'] == 'accept'}
    main_turnins = {x['quest'] for g in guides for st in g.steps for x in st['goals'] if x['t'] == 'turnin'}
    main_acc_goal = {x['quest']: x for g in guides for st in g.steps for x in st['goals'] if x['t'] == 'accept'}
    for d in DUNGEONS:  # hand-ins an earlier dungeon guide does count as done
        main_turnins |= {x['quest'] for st in d['steps'] for x in st['goals'] if x['t'] == 'turnin'}
    for d in DUNGEONS:
        have_acc = {x['quest'] for st in d['steps'] for x in st['goals'] if x['t'] == 'accept'}
        need = sorted(q for q in d['quests'] if q not in have_acc)
        pre_steps, acc_steps, done = [], [], set(have_acc)

        def chain(q, depth=0):
            r = db.quest(q)
            if not r or depth > 12:
                return
            anyof = [p for p in r['pre'] if db.quest(p)]
            pick = [p for p in anyof if p in main_accepts or p in done][:1] or anyof[:1]
            for p in list(r['preAll']) + pick:
                if p in done:
                    continue
                chain(p, depth + 1)
                if p in done:
                    continue
                done.add(p)
                if p in main_turnins:
                    continue  # the leveling guide hands it in on its route
                gv, fn = _giver(p), _giver(p, 'finish')
                if not gv or not fn:
                    log.append('%s: prerequisite %d has no giver or finisher in the data; left out' % (d['slug'], p))
                    continue
                pre_steps.append({'goals': [{'t': 'accept', 'quest': p, gv[0]: gv[1]}]})
                if db.quest(p)['objs']:
                    pre_steps.append({'goals': [{'t': 'complete', 'quest': p}]})
                pre_steps.append({'goals': [{'t': 'turnin', 'quest': p, fn[0]: fn[1]}]})
                log.append('%s: prerequisite %d %s' % (d['slug'], p, db.quest(p)['title']))

        for q in need:
            chain(q)
            if q in d['inside'] or q in done:
                continue
            gv = _giver(q)
            if gv:
                acc_steps.append({'goals': [{'t': 'accept', 'quest': q, gv[0]: gv[1]}]})
                done.add(q)
            elif q in main_acc_goal:  # no giver in the data: the leveling guide's own accept (its place)
                acc_steps.append({'goals': [dict(main_acc_goal[q], optional=None)]})
                done.add(q)
        d['steps'] = pre_steps + acc_steps + d['steps']
    # a quest worked in two dungeon tabs (Into the Scarlet Monastery: Library, then Armory and Cathedral): its
    # hand-in in the later tab waits for the quest to be done, as the earlier tab may not have been run
    worked = {}
    for d in DUNGEONS:
        for st in d['steps']:
            for x in st['goals']:
                if x['t'] in WORK_T and x.get('quest'):
                    worked.setdefault(x['quest'], set()).add(d['slug'])
    for d in DUNGEONS:
        for i, st in enumerate(d['steps']):
            ti = [x['quest'] for x in st['goals'] if x['t'] == 'turnin' and len(worked.get(x['quest'], ())) > 1]
            if ti:
                have = {w.get('q') for w in (st.get('when') or []) if w.get('k') == 'complete'}
                d['steps'][i] = dict(st, when=list(st.get('when') or []) + [{'k': 'complete', 'q': q} for q in ti if q not in have])
                log.append('%s: hand-in of %s waits for the quest (worked in two tabs)' % (d['slug'], ti))
        log.append('%s: %d steps (%d prerequisite, %d pick-up)' % (d['slug'], len(d['steps']), len(pre_steps), len(acc_steps)))
