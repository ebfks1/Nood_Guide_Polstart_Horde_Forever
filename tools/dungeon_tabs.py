# Dungeon guides (1.0.8): each dungeon run leaves the leveling guide for a guide of its own, which Nood's
# setup addon offers in a new Polestar tab once the character reaches the dungeon's level.
#   dungeon guide = prerequisite chains the leveling guide never does (Test of Faith ... for the Scarlet
#                   Monastery) -> the dungeon's quests at their givers -> the way to the entrance -> the run
#                   (BalCon's steps inside) -> the hand-ins after it (taken out of the leveling guides).
#   leveling guide = the questing route, without the run and its hand-ins; it goes on while the tab is open.
import re
from convert import T, db, PREREQ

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
    """True when an objective's targets are all placed outdoors (a drop also found inside is not outdoors only)."""
    t, i = o[0], o[1]
    if t == 1:
        return _placed(db.n.get(i))
    if t == 2:
        it = db.item(i)
        srcs = [db.n.get(n) for n, _ in (it[1] if it else [])] + \
               [db.o.get(abs(x[0] if isinstance(x, tuple) else x)) for x in (it[2] if it and len(it) > 2 else [])]
        return bool(srcs) and any(_placed(r) for r in srcs) and not any(_bare(r) for r in srcs)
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


ENTER = re.compile(r'\b[Ee]nter\b|\bentrance\b|입장|들어가|입구')


def _texts(st):
    out = []
    for g in st['goals']:
        for key in ('note', 'text'):
            v = g.get(key)
            if v is not None:
                out.extend(text_of(v))
    if st.get('note'):
        out.extend(text_of(st['note']))
    return [x for x in out if x]


def _outdoor_giver(g):
    return g['t'] in ('accept', 'turnin') and (('npc' in g and _placed(db.n.get(g['npc'])))
                                               or ('object' in g and _placed(db.o.get(g['object']))))


DOOR_NAMES = {  # words in BalCon's "enter" line that name the dungeon, beyond its own name
    'Excavation Site: Wetlands': ['Excavation Site', '발굴 현장'], 'City of Dalaran': ['Dalaran dungeon', '달라란 던전'],
    'The Drowned City': ['Drowned', '가라앉은'], 'Sunken Temple': ['sunken temple', 'Atal', '아탈'],
    'Blackrock Depths': ['Blackrock Mountain', '검은바위 산'], 'Blackrock Spire': ['Blackrock Mountain', '검은바위 산'],
    "Krol'dok Stronghold": ['fortress gates', '요새'], 'Scarlet Monastery': ['Scarlet Monastery', '붉은십자군'],
}


def _at_door(g, dg):
    """A goal done at a dungeon's door: its giver stands within a few yards of it, or it has no place at all."""
    if g['t'] not in ('accept', 'turnin', 'complete') or g.get('optional'):
        return False
    if 'map' in g:
        return g['map'] == dg['map'] and ((g['x'] - dg['x']) ** 2 + (g['y'] - dg['y']) ** 2) ** 0.5 < 6
    rec = db.n.get(g['npc']) if 'npc' in g else db.o.get(g['object']) if 'object' in g else None
    if rec is None:
        return g['t'] == 'complete'
    p = rec.split(';')
    try:
        return int(p[1]) == dg['map'] and ((float(p[4]) - dg['x']) ** 2 + (float(p[5]) - dg['y']) ** 2) ** 0.5 < 6
    except (ValueError, IndexError):
        return False


def _is_door(st, names):
    t = ' '.join(_texts(st))
    if not any(n.lower() in t.lower() for n in names):
        return False
    if re.search(r'\b[Ee]nter\b|입장|들어가', t):
        return True
    # "… entrance" names a door only on a plain walk there ("Hezrul Bloodmark near the Wailing Caverns
    # entrance" is a quest outside)
    return bool(re.search(r'\bentrance\b|입구', t)) and all(x['t'] == 'goto' for x in _work(st))


def door_run(steps, h, end, en='', ko=''):
    """BalCon's own shape: a line that takes the player into this dungeon ("Enter Uldaman in northern Badlands"),
    then the steps done inside, up to the first one back outside (a quest giver standing outdoors, a flight, a
    hearth, another walk). A section can go in more than once (Graveyard, then the Library at level 33).
    -> the inside indices, or [] when no line in the section takes the player into this dungeon."""
    names = [n for n in [en, ko] + DOOR_NAMES.get(en, []) if n]
    out, k0 = [], h

    def is_door(st):
        return _is_door(st, names)
    while True:
        door = next((k for k in range(k0, end) if is_door(steps[k]) and not steps[k].get('along')), None)
        if door is None:
            return out
        dg = next((x for x in _work(steps[door]) if x['t'] == 'goto' and 'map' in x), None)
        k = door if dg is None else door + 1
        got = False
        while k < end:
            st = steps[k]
            w = _work(st)
            if not (st.get('along') or not w):
                if any(x['t'] in TRAVEL_T or x['t'] in ('getfp', 'sethome', 'level') for x in w) \
                        or any(_outdoor_giver(x) for x in w) or any(x['t'] not in INSIDE_T for x in w):
                    # quests at the door, before going in (Razorfen Downs: Myriam Moonsinger, Ambassador Malcin)
                    if not (dg and not got and all(_at_door(x, dg) for x in w)):
                        break
                else:
                    got = True
                out.append(k)
            k += 1
        k0 = max(k, door + 1)
        # going back in (Scarlet Monastery: "the Library at level 33", the Into The Scarlet Monastery pick-up once
        # 33): the few steps between leaving and the next door of this dungeon belong to the run
        nxt = next((j for j in range(k0, min(end, k0 + 5)) if is_door(steps[j]) and not steps[j].get('along')), None)
        if out and nxt is not None:
            out += [j for j in range(k0, nxt) if _work(steps[j]) and not steps[j].get('along')]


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
        # a run counts when the data puts one of its steps inside, or it starts right at the dungeon: at its
        # header, or just after the step that takes the player in ("Enter Uldaman", "입구로 들어가세요")
        prev = k - 1
        while prev > h and (steps[prev].get('along') or not _work(steps[prev])):
            prev -= 1
        at_door = (k - h) <= 2 or bool(ENTER.search(' '.join(str(x) for x in _texts(steps[prev]))))
        if any(strong_inside(steps[x]) for x in run) or at_door:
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
OFFER = {'Ruins of Lordaeron': 16, 'Wailing Caverns': 18, 'Shadowfang Keep': 22, 'Blackfathom Deeps': 24,
         'Blackrock Spire': 57,  # Spire: The Darkstone Tablet and The Matron Protectorate need level 57 (game data)
         # players' recorded entry levels (Polestar data/codex/recorded.json, 25th percentile; user 12-06 "38 or more"):
         # The Drowned City 37.7 (its quests are 38-40), Krol'dok 43.7 (Polestar's own floor 43; it lies at the end of the
         # Riverglades, offered at 42), Uldaman 43.2 (BalCon's own "at least 43" before it)
         'The Drowned City': 38, "Krol'dok Stronghold": 43, 'Uldaman': 43}
# The level a tab is first offered at, to do its prerequisite chain on the way (user 12-15: "when the prerequisites can be
# taken, open the tab and do them; below the dungeon's level, say at which level to come back"). Only where the chain
# lies on or beside Polestar's own leveling route at that level (its default guides take some of the same quests, which
# then tick off in the tab too); a chain far from the route (Razorfen Downs' Orgrimmar and Undercity pick-ups, Maraudon's
# Desolace, the Excavation Site's Hammerfall) waits for the dungeon's level and is picked up with its quests.
PRE = {
    'Scarlet Monastery': 28,   # the Tests of Faith, Endurance and Strength in Thousand Needles (min 25), then Lore
    'City of Dalaran': 30,     # the key, Prison Break In and the patrols in Hillsbrad and Alterac (min 30; Polestar 29-31)
    'The Drowned City': 32,    # The Vile Reef, the Gurubashi book and the cave in Stranglethorn (min 30; Polestar 32-34)
    'Uldaman': 37,             # Solution to Doom and the reagent runs in the Badlands (Polestar 37-38)
    "Zul'Farrak": 43,          # Screecher Spirits, Scarab Shells, Troll Temper (Polestar Feralas 42-45, min 40)
    'Sunken Temple': 47,       # Pool of Tears, The Atal'ai Exile, Fel'Zerul (min 38; Polestar Hinterlands 47-49)
    'Stratholme': 55,          # the Eastern Plaguelands chains at Light's Hope (min 52; Polestar 55-57)
}
# 12-19 (user): "the right level is the final boss's level minus 3". The level of each dungeon's last boss, from
# Polestar's Codex (its Dungeons pages: the boss NPCs' levels) and, for Forever's own dungeons that the Codex gives no
# levels for, warcraft.wiki.gg (Shade of the Archmage 33, the Drowned City's final boss 40, Overlord Mugg 45, the Relic
# Guardian 31). A tab is offered at that level - 3; it overrides OFFER and BalCon's levels. Scarlet Monastery: its first
# tab ends in the Library (Arcanist Doan 37; user 12-19: offer it at 32, so 35 here), its second in the Cathedral (Whitemane and Mograine 42). Left out:
# Ruins of Lordaeron (no level for its last boss in either source) and Blackrock Depths (run in two tabs, the first
# not to the end).
BOSS = {'Ragefire Chasm': 16, 'Wailing Caverns': 22, 'Shadowfang Keep': 26, 'Blackfathom Deeps': 28,
        'Excavation Site: Wetlands': 31, 'Scarlet Monastery': 35, 'Scarlet Monastery 2': 42, 'Razorfen Kraul': 33,
        'City of Dalaran': 33, 'The Drowned City': 40, 'Razorfen Downs': 41, "Krol'dok Stronghold": 45, 'Uldaman': 47,
        "Zul'Farrak": 48, 'Maraudon': 51, 'Sunken Temple': 55, 'Blackrock Spire': 60, 'Stratholme': 62}
BOTH = set()  # 1.0.15 kept A Vengeful Fate in the leveling guide too; since 12-06 the Kraul tab alone takes it (strip)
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
        en0, ko0, _ = star_info(steps[h])
        ko0 = re.sub(r'\s*\(.*?\)\s*$', '', ko0).strip()
        ins = door_run(steps, h, end, EN_NAME.get(ko0, en0), ko0) or clusters(steps, h, end)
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
        boss = BOSS.get(en + (' 2' if en == 'Scarlet Monastery' and '무기고' in ko_title else ''))
        if boss:
            lo = boss - 3
            hi = max(hi, lo + 1)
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
        if not any(x['t'] == 'goto' for k in lead + ins for x in steps[k]['goals']):
            # no way in on the tab (Razorfen Downs: quests at the door come first): the section's walk to the door
            names = [n for n in [EN_NAME.get(ko0, en0), ko0] + DOOR_NAMES.get(EN_NAME.get(ko0, en0), []) if n]
            door = next((k for k in range(ins[0] - 1, h, -1) if _is_door(steps[k], names)
                         and all(x['t'] == 'goto' for x in _work(steps[k]))), None)
            if door is not None:
                lead.append(door)
        # pick-ups the leveling guide keeps too: A Vengeful Fate is taken in Thunder Bluff before Thousand Needles, which
        # comes before the Kraul (1.0.15); the tab ticks it off when the leveling guide did it
        both = [k for k in picks if all(x['t'] != 'accept' or x.get('quest') in BOTH for x in steps[k]['goals'])
                and any(x['t'] == 'accept' for x in steps[k]['goals'])]
        picks = [k for k in picks if k not in both]
        lead = [k for k in lead if k not in both]
        idx = sorted(set(lead + ins + picks))
        # the section's own prerequisite work before the door (Dalaran: the key, the bloodstones, the patrols, the
        # way along the lake): copied into the tab in BalCon's order; the leveling guide keeps it too (same quests,
        # so either tab ticks them off). Only steps that are all about the run's prerequisite chains.
        closure = _closure(pq)
        copies = [k for k in range(h + 1, ins[0]) if k not in idx and not steps[k].get('along')
                  and [x for x in steps[k]['goals'] if x['t'] != 'note']
                  and all(x['t'] in ('accept', 'turnin') + WORK_T and x.get('quest') in closure
                          for x in steps[k]['goals'] if x['t'] != 'note')]
        copies = sorted(set(copies) | set(both))
        n = len(DUNGEONS) + 1
        # Dalaran moved after Razorfen Kraul and the Scarlet Monastery (1.0.15): the tabs keep their numbers, so a tab
        # a player already opened (Polestar keys it by the guide id) and the saved "open / skip" stay theirs
        n = {7: 8, 8: 9, 9: 7}.get(n, n)
        d = {'slug': slugify(en, n), 'en': en, 'ko': ko, 'title_ko': ko_title, 'title_en': en_title, 'min': lo, 'max': hi,
             'stem': g.stem, 'zone': g.zone, 'idx': idx, 'copies': set(copies),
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
        for d in DUNGEONS:
            if k in d.get('copies', ()) and d['stem'] == g.stem:
                c = dict(st)
                c.pop('label', None)
                d['steps'].append(c)
        if k in starts:
            d = starts[k]
            for q in d['quests']:
                OWNER[q] = d
        if k in take:
            d = next(x for x in DUNGEONS if k in x.get('idx', ()) and x['stem'] == g.stem)
            s2 = dict(st)
            # a pick-up inside the dungeon (no giver, no place) must wait for the player there: not optional in its tab,
            # or the tab passes it at once and every later step of that quest with it (the player never had the quest)
            s2['goals'] = [dict(x, optional=None, wasopt=True) if x['t'] == 'accept' and x.get('optional')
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


def _closure(qs):
    """The quests and every quest before them in their chains (official data)."""
    out, todo = set(), list(qs)
    while todo:
        q = todo.pop()
        if q in out:
            continue
        out.add(q)
        r = db.quest(q)
        if r and len(out) < 400:
            todo += list(r['pre']) + list(r['preAll']) + PREREQ.get(q, [])
    return out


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


OBJ_NOTE = {  # the objective of a quest BalCon picks up but never says how to do
    1160: ('Find the book "The Beginnings of the Undead Threat" on a shelf in the Scarlet Monastery Library',
           '붉은십자군 수도원 도서관 책장에서 퀘스트 책(언데드 위협의 시작)을 찾으세요'),
}


def _obj_note(q):
    n = OBJ_NOTE.get(q)
    return T(*n) if n else None


def finish(guides, log):
    """After every leveling guide: the dungeon guides' prerequisite chains and pick-ups."""
    _finish(guides, log)
    hold(log)


def hold(log):
    """A tab offered before its dungeon's level (PRE): the prerequisites first, then "reach level N" before the first
    pick-up the player is still too low for and before the way in. Polestar holds the tab there; the player levels in
    the leveling tab meanwhile, and Nood's card brings them back at level N."""
    for d in DUNGEONS:
        pre = PRE.get(d['en'])
        if d['en'] == 'Scarlet Monastery' and any(x.get('pre') for x in DUNGEONS if x is not d and x['en'] == d['en']):
            pre = None  # the second Scarlet Monastery tab (Armory, Cathedral): no chain of its own
        if not pre or pre >= d['min']:
            continue
        d['pre'] = pre
        steps = d['steps']
        # the way in: the first walk, or the first step of the run itself (Dalaran's tab has no walk: "go in" is its
        # first objective)
        door = next((i for i, st in enumerate(steps) if any(x['t'] == 'goto' or (x['t'] in WORK_T and x.get('quest') in d['quests'])
                                                             for x in st['goals'])), len(steps))
        low = next((i for i, st in enumerate(steps[:door]) if any(
            x['t'] == 'accept' and (db.quest(x['quest']) or {}).get('min', 0) and db.quest(x['quest'])['min'] > pre
            for x in st['goals'] if x.get('quest'))), door)
        at = min(door, low)
        lv = d['min']
        steps.insert(at, {'goals': [{'t': 'level', 'level': lv, 'keepnote': True, 'note': T(
            'Dungeon level %d: until then, go back to your leveling tab. Nood tells you when you reach it.' % lv,
            '던전은 %d레벨부터: 그때까지 레벨업 탭으로 돌아가 렙업하세요. %d레벨이 되면 Nood가 알려 줍니다.' % (lv, lv))}]})
        log.append('%s: offered at %d (prerequisites), holds for level %d before step %d of %d' % (d['slug'], pre, lv, at, len(steps)))


def _finish(guides, log):
    main_accepts = {x['quest'] for g in guides for st in g.steps for x in st['goals'] if x['t'] == 'accept'}
    main_turnins = {x['quest'] for g in guides for st in g.steps for x in st['goals'] if x['t'] == 'turnin'}
    main_acc_goal = {x['quest']: x for g in guides for st in g.steps for x in st['goals'] if x['t'] == 'accept'}
    main_ti_goal = {x['quest']: x for g in guides for st in g.steps for x in st['goals'] if x['t'] == 'turnin'}
    # who the leveling guide gives a quest to (Compendium of the Fallen: not Undead): the tab's copy keeps it
    main_only = {x['quest']: st['only'] for g in guides for st in g.steps if st.get('only')
                 for x in st['goals'] if x['t'] in ('accept', 'turnin')}

    # how the leveling guide does a quest's objectives (a place, a talk, an exploration): the tab's chain copies it
    main_work = {}
    for g in guides:
        for st in g.steps:
            for x in st['goals']:
                if x['t'] in WORK_T and x.get('quest'):
                    main_work.setdefault(x['quest'], []).append(x)

    def work_steps(q):
        xs = main_work.get(q)
        if xs:
            one = {}  # each objective once (BalCon may name it twice, by level); the one with a place wins
            for x in xs:
                key = (x['t'], x.get('item'), x.get('target'), x.get('npc'), x.get('object'), x.get('oi'))
                if key not in one or ('map' in x and 'map' not in one[key]):
                    one[key] = x
            if any('map' in x for x in one.values()):  # a bare "complete" next to placed ones adds nothing
                one = {k: x for k, x in one.items() if 'map' in x or x['t'] != 'complete'}
            return [{'goals': [dict(x, optional=None) for x in one.values()]}]
        return [{'goals': [{'t': 'complete', 'quest': q}]}] if db.quest(q)['objs'] else []

    def aud(q, step):
        if main_only.get(q) and not step.get('only'):
            step['only'] = main_only[q]
        return step
    all_turnins = set(main_turnins)
    for d in DUNGEONS:
        all_turnins |= {x['quest'] for st in d['steps'] for x in st['goals'] if x['t'] == 'turnin'}
    earlier_tabs = set()  # hand-ins an earlier dungeon tab does: done by the time this tab opens
    for d in DUNGEONS:
        have_acc = {x['quest'] for st in d['steps'] for x in st['goals'] if x['t'] == 'accept'}
        tab_ti = {x['quest'] for st in d['steps'] for x in st['goals'] if x['t'] == 'turnin'}
        tab_work = {x['quest'] for st in d['steps'] for x in st['goals'] if x['t'] in WORK_T and x.get('quest')}
        need = sorted(q for q in d['quests'] if q not in have_acc)
        pre_steps, acc_steps, done = [], [], set(have_acc)

        def chain(q, depth=0):
            r = db.quest(q)
            if not r or depth > 12:
                return
            anyof = [p for p in r['pre'] if db.quest(p)]
            pick = [p for p in anyof if p in main_accepts or p in done][:1] or anyof[:1]
            for p in list(r['preAll']) + [x for x in PREREQ.get(q, []) if x not in r['preAll']] + pick:
                if p in done:
                    continue
                chain(p, depth + 1)
                if p in done:
                    continue
                done.add(p)
                if p in earlier_tabs:
                    continue
                # the leveling guide may do this chain too; the tab can open before it gets there (the tab's
                # steps then show the chain, and they pass by themselves once the leveling guide has done them)
                gv, fn = _giver(p), _giver(p, 'finish')
                # no giver in the data (Enemies in the Water): the leveling guide's own accept / hand-in, its place
                acc = {'t': 'accept', 'quest': p, gv[0]: gv[1]} if gv else \
                    dict(main_acc_goal[p], optional=None) if p in main_acc_goal else None
                ti = {'t': 'turnin', 'quest': p, fn[0]: fn[1]} if fn else \
                    dict(main_ti_goal[p], optional=None) if p in main_ti_goal else None
                if p in tab_ti:  # the tab hands it in itself (Lost Satchel: inside; Rear Guard Patrol: its own steps)
                    if acc:
                        pre_steps.append(aud(p, {'goals': [acc]}))
                    if p not in tab_work:
                        pre_steps.extend(aud(p, w) for w in work_steps(p))
                    continue
                if not acc or not ti:
                    log.append('%s: prerequisite %d has no giver or finisher in the data; left out' % (d['slug'], p))
                    continue
                pre_steps.append(aud(p, {'goals': [acc]}))
                pre_steps.extend(aud(p, w) for w in work_steps(p))
                pre_steps.append(aud(p, {'goals': [ti]}))
                log.append('%s: prerequisite %d %s' % (d['slug'], p, db.quest(p)['title']))

        for q in sorted(set(d['quests']) | have_acc):  # the tab's own pick-ups need their chains too
            chain(q)
        for q in need:
            if q in d['inside'] or q in done:
                continue
            gv = _giver(q)
            if gv:
                acc_steps.append(aud(q, {'goals': [{'t': 'accept', 'quest': q, gv[0]: gv[1]}]}))
                done.add(q)
            elif q in main_acc_goal:  # no giver in the data: the leveling guide's own accept (its place)
                acc_steps.append(aud(q, {'goals': [dict(main_acc_goal[q], optional=None)]}))
                done.add(q)
        d['steps'] = pre_steps + acc_steps + d['steps']
        all_turnins |= {x['quest'] for st in pre_steps for x in st['goals'] if x['t'] == 'turnin'}
        # a quest the tab takes or works that nothing hands in (BalCon leaves some for "later"): hand it in here
        worked_here = {x['quest'] for st in d['steps'] for x in st['goals'] if x['t'] in WORK_T and x.get('quest')}
        taken_here = [x['quest'] for st in d['steps'] for x in st['goals'] if x['t'] == 'accept' and x.get('quest')]
        for q in dict.fromkeys(taken_here + sorted(worked_here)):
            if q in all_turnins:
                continue
            fn = _giver(q, 'finish')
            r = db.quest(q)
            if not fn or not r:
                log.append('%s: %d has no hand-in anywhere and no finisher in the data' % (d['slug'], q))
                continue
            if r['objs'] and q not in worked_here:  # done in the run: after its last objective step
                at = max([i for i, st in enumerate(d['steps']) if any(x['t'] in WORK_T for x in st['goals'])
                          and i >= len(pre_steps) + len(acc_steps)] or [len(d['steps']) - 1]) + 1
                d['steps'].insert(at, aud(q, {'goals': [{'t': 'complete', 'quest': q, 'note': _obj_note(q)}], 'when': [{'k': 'onquest', 'q': [q]}]}))
            d['steps'].append(aud(q, {'goals': [{'t': 'turnin', 'quest': q, fn[0]: fn[1]}], 'when': [{'k': 'complete', 'q': q}]}))
            all_turnins.add(q)
            log.append('%s: hand-in added for %d %s (nothing handed it in)' % (d['slug'], q, r['title']))
        earlier_tabs |= {x['quest'] for st in d['steps'] for x in st['goals'] if x['t'] == 'turnin'}
        log.append('%s: %d steps (%d prerequisite, %d pick-up)' % (d['slug'], len(d['steps']), len(pre_steps), len(acc_steps)))
    # the run's quests given by someone standing outside (The Drowned City: Kin'weelay and Aggro'gosh in Grom'gol, where
    # BalCon said "inside"): picked up before the way in, and not optional (an all-optional step passes at once)
    for d in DUNGEONS:
        steps = d['steps']
        door = next((i for i, st in enumerate(steps) if any(x['t'] == 'goto' for x in st['goals'])), None)
        if door is None:
            continue
        worked = {x['quest'] for st in steps[door:] for x in st['goals'] if x['t'] in WORK_T and x.get('quest')}
        moved = []
        for st in steps[door + 1:]:
            if any(x['t'] == 'level' for x in st['goals']):
                break  # past "level 33" (Scarlet Monastery Library): a pick-up there waits for that level
            keep = []
            for x in st['goals']:
                if x['t'] == 'accept' and x.get('quest') in worked and _outdoor_giver(x):
                    moved.append(dict(x, optional=None))
                else:
                    keep.append(x)
            st['goals'] = keep
        if moved:
            d['steps'] = [st for st in steps[:door]] + [{'goals': moved}] + [st for st in steps[door:] if st['goals']]
            log.append('%s: %s picked up before the way in (their givers stand outside)' % (d['slug'], [x['quest'] for x in moved]))
    # an inside pick-up the route can't unlock (Krol'dok: "Tome of Twilight" wants a long Forever chain the guide
    # never does) stays optional, or the tab would wait for it forever
    for d in DUNGEONS:
        for st in d['steps']:
            for i, x in enumerate(st['goals']):
                if x.pop('wasopt', None):
                    r = db.quest(x['quest'])
                    need_all = list(r['preAll'] if r else []) + PREREQ.get(x['quest'], [])
                    any_of = list(r['pre'] if r else [])
                    said_if = re.search(r'\b[Ii]f\b[^.]*\b(offers?|offered|can)\b', ' '.join(text_of(x.get('note')) if x.get('note') else []))
                    if said_if or any(p not in all_turnins for p in need_all) or (any_of and not any(p in all_turnins for p in any_of)):
                        st['goals'][i] = dict(x, optional=True)
                        log.append('%s: %d stays optional (its prerequisites are not on the route)' % (d['slug'], x['quest']))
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


# The leveling guides do normal quests only (user 12-06: "30-40 is unblocked with normal quests only; gather the
# prerequisites in the dungeon tab when it opens, and the normal route just says so in a line"). After finish(): every
# goal of a quest a dungeon tab takes care of (the dungeon's own quests, and the prerequisite chains below) leaves the
# leveling guide; the first place it stood gets a short note naming the tab. Normal quests on the route that only
# happen to sit in a chain (the Tests of Faith, Endurance and Strength in Thousand Needles, The Vile Reef) stay.
STRIP_PRE = {
    'City of Dalaran': [96988, 96986, 93680, 544, 545, 92434, 96984],  # the key, the bloodstones, the patrols, the lake
    'The Drowned City': [95748, 95770, 95773],  # the book at Zul'Kunda, the cave, the tridents
}
# Quests the leveling guide still takes because it passes their giver before the tab's card shows (the tab would send
# you back): Shadowshard Fragments in Orgrimmar (~44, Maraudon 48), Tiara of the Deep in Dustwallow (~44, Zul'Farrak 45),
# Jammal'an in the Hinterlands and Into the Depths / Secret of the Circle / The God Hakkar in Tanaris (~50, Sunken Temple
# 51), the Uldaman quests in the Badlands at the start of 40-50 (~41, Uldaman 43), The Royal Rescue in Orgrimmar and KILL ON SIGHT at Kargath (~55, the second Blackrock Depths 57). The rest are taken where the tab is open.
KEEP_ON_ROUTE = {1149, 1150, 1151, 1152, 629, 7068, 2846, 1446, 3446, 3447, 3528, 4003, 4082, 2418, 709, 2202}
PRE_KO = {'City of Dalaran': '달라란', 'The Drowned City': '가라앉은 도시'}


def strip(guides, log, stems=('07', '08', '09')):
    owner = {}
    for d in DUNGEONS:
        tab_acc = {x['quest'] for st in d['steps'] for x in st['goals'] if x['t'] == 'accept' and x.get('quest')}
        for q in d['quests'] | set(STRIP_PRE.get(d['en'], [])):
            if q in tab_acc and q not in KEEP_ON_ROUTE:
                owner.setdefault(q, d)
    for g in guides:
        if not any(g.stem.startswith(s) for s in stems):
            continue
        out, pending, said = [], [], set()
        for st in g.steps:
            gone = [x for x in st['goals'] if x.get('quest') in owner and x['t'] in ('accept', 'turnin') + WORK_T]
            if gone:
                for x in gone:
                    d = owner[x['quest']]
                    if d['slug'] not in said:
                        said.add(d['slug'])
                        pending.append(d)
                log.append('%s: %s left to the dungeon tabs' % (g.stem, [(x['t'], x['quest']) for x in gone]))
                rest = [x for x in st['goals'] if x not in gone]
                if not [x for x in rest if x['t'] != 'note']:
                    continue
                st = dict(st, goals=rest)
            if pending and not st.get('along') and not st.get('when'):
                real = [i for i, x in enumerate(st['goals']) if x['t'] != 'note']
                if real:
                    names_ko = ', '.join(dict.fromkeys(d['title_ko'] for d in pending))
                    names_en = ', '.join(dict.fromkeys(d['title_en'] for d in pending))
                    i = real[0]
                    goals = list(st['goals'])
                    goals[i] = dict(goals[i], keepnote=True, note=T(
                        'Dungeon tab: the %s quests and their prerequisites from here are in its tab' % names_en,
                        '◆ 여기서 받는 %s 퀘스트·선행은 던전 탭에서 안내합니다' % names_ko))
                    st = dict(st, goals=goals)
                    pending = []
            out.append(st)
        g.steps = out
