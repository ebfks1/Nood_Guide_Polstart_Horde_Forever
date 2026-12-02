#!/usr/bin/env python3
"""Walk every Nood guide the way a player would and report what cannot work.

Simulates characters (each race with each class seen in the guides) through: their starting guide -> 12-25 -> ... -> 50-60,
opening each dungeon guide when the estimated level reaches its offer level (Dungeons.lua). Three level profiles
(slow / even / fast) so the `when level` gates are tried on both sides.

Checks (each finding names guide, step number, quest):
  E accept-prereq   an accept before its prerequisite is handed in
  E no-quest        an objective or hand-in for a quest not in the log (and not gated on it)
  E fly-unknown     a flight to a place whose flight path was never learned
  E hearth-wrong    a hearth to a place that is not the bound inn
  W stranded        a quest accepted and never handed in (left in the log)
  W log-full        more than 20 quests in the log
  W accept-level    an accept whose minimum level is above the estimated level
  W jump            two steps far apart on the same map with no travel between
"""
import os, re, sys, glob, json, math, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import psdata
db = psdata.DB()

PACK = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/nood_guide_polstart_horde_forever/packs/nood/guides'
DUNGEONS_LUA = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(PACK))), 'setup/NoodGuide_Setup/Dungeons.lua')

GOAL = re.compile(r'^  (accept|turnin|complete|kill|collect|interact|use|goto|fly|getfp|hearth|sethome|level|task|note)\b\s*(.*)$')


def parse(path):
    g = {'id': None, 'steps': [], 'levels': (1, 60), 'next': None, 'race': None, 'file': os.path.basename(path)}
    st = None
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('guide '):
            g['id'] = line.split()[1]
        elif line.startswith('levels '):
            a, b = line.split()[1].split('-')
            g['levels'] = (int(a), int(b))
        elif line.startswith('next '):
            g['next'] = line.split()[1]
        elif line.startswith('race '):
            g['race'] = [x.strip() for x in line[5:].split(',')]
        elif line == 'step':
            st = {'when': [], 'only': None, 'along': False, 'label': None, 'until': None, 'goals': [], 'map': None, 'n': len(g['steps']) + 1}
            g['steps'].append(st)
        elif st is not None and line.startswith('  '):
            s = line.strip()
            if s.startswith('when '):
                st['when'].append(s[5:])
            elif s.startswith('only '):
                st['only'] = [x.strip() for x in s[5:].split(',')]
            elif s.startswith('along'):
                st['along'] = True
                m = re.search(r'until (\S+)', s)
                st['until'] = m.group(1) if m else None
            elif s.startswith('label '):
                st['label'] = s.split()[1]
            elif s.startswith('zone map '):
                st['map'] = int(s.split()[2])
            else:
                m = GOAL.match(line)
                if m:
                    t, rest = m.group(1), m.group(2)
                    goal = {'t': t, 'raw': rest}
                    body = rest.split(' -- ')[0]
                    mq = re.match(r'(\d+)', body)
                    if t in ('accept', 'turnin', 'complete') and mq:
                        goal['q'] = int(mq.group(1))
                    mq = re.search(r'quest (\d+)', body)
                    if t in ('kill', 'collect', 'interact', 'use') and mq:
                        goal['q'] = int(mq.group(1))
                    for key in ('npc', 'item', 'object'):
                        mk = re.search(r'\b%s (\d+)' % key, body)
                        if mk:
                            goal[key] = int(mk.group(1))
                    mc = re.search(r'@?\b(\d+(?:\.\d+)?),(\d+(?:\.\d+)?)(?:.*?map (\d+))?', body)
                    if mc and t in ('goto', 'kill', 'collect', 'interact', 'complete', 'use'):
                        goal['xy'] = (float(mc.group(1)), float(mc.group(2)), int(mc.group(3)) if mc.group(3) else st['map'])
                    mn = re.search(r'"([^"]+)"', body)
                    if t in ('fly', 'getfp', 'hearth', 'sethome') and mn:
                        goal['place'] = mn.group(1)
                    if t == 'level':
                        goal['level'] = int(re.match(r'(\d+)', body).group(1)) if re.match(r'\d+', body) else 0
                    goal['optional'] = ' optional' in (' ' + body)
                    st['goals'].append(goal)
    return g


def npc_xy(n):
    r = db.n.get(n)
    if not r or ';' not in r:
        return None
    f = r.split(';')
    try:
        return float(f[4]), float(f[5]), int(f[1])
    except (ValueError, IndexError):
        return None


def load():
    gs = {}
    for p in sorted(glob.glob(os.path.join(PACK, '*.guide'))):
        g = parse(p)
        gs[g['id']] = g
    dungeons = []
    if os.path.exists(DUNGEONS_LUA):
        for m in re.finditer(r'slug = "([^"]+)".*?min = (\d+), max = (\d+)', open(DUNGEONS_LUA, encoding='utf-8').read()):
            dungeons.append((m.group(1), int(m.group(2)), int(m.group(3))))
    return gs, dungeons


CLASSES = ['Warrior', 'Shaman', 'Hunter', 'Rogue', 'Mage', 'Warlock', 'Priest', 'Druid', 'Paladin']
CAPITAL = {1454: 'Orgrimmar', 1456: 'Thunder Bluff', 1458: 'Undercity'}
VALID = {'Orc': ['Warrior', 'Hunter', 'Rogue', 'Shaman', 'Warlock', 'Mage'],
         'Troll': ['Warrior', 'Hunter', 'Rogue', 'Priest', 'Shaman', 'Mage', 'Warlock'],
         'Tauren': ['Warrior', 'Hunter', 'Shaman', 'Druid'],
         'Undead': ['Warrior', 'Rogue', 'Priest', 'Mage', 'Warlock', 'Paladin'],
         'Skyborne': ['Warrior', 'Hunter', 'Rogue', 'Priest', 'Shaman', 'Mage', 'Warlock', 'Druid', 'Paladin']}
RACES = {'Orc': 'nood/01-durotar', 'Troll': 'nood/01-durotar', 'Tauren': 'nood/02-mulgore',
         'Undead': 'nood/03-tirisfal', 'Skyborne': 'nood/04-zephras'}
HOME = {'Orc': None, 'Troll': None, 'Tauren': None, 'Undead': None, 'Skyborne': None}


def applies_only(st, race, cls):
    if not st['only']:
        return True
    cl = [x for x in st['only'] if x in CLASSES]
    ra = [x for x in st['only'] if x not in CLASSES and x not in ('Horde', 'Alliance')]
    return (not cl or cls in cl) and (not ra or race in ra)


class Sim:
    def __init__(self, gs, dungeons, race, cls, bias):
        self.gs, self.dungeons, self.race, self.cls, self.bias = gs, dungeons, race, cls, bias
        self.log, self.done, self.home = {}, set(), HOME[race]
        self.fps = {'Orc': {'Orgrimmar'}, 'Troll': {'Orgrimmar'}, 'Tauren': {'Thunder Bluff'}, 'Undead': {'Undercity'}}.get(race, set())
        self.level = 1.0
        self.findings = []
        self.opened = set()
        self.where = None
        self.taken_at = {}
        self.at = None  # the flight point town the character stands at (after a flight, hearth or getfp)

    def f(self, kind, g, st, msg):
        self.findings.append((kind, g['file'], st['n'] if st else 0, msg))

    def holds(self, w):
        m = re.match(r'level<(\d+)', w)
        if m:
            return self.level < int(m.group(1))
        m = re.match(r'level>=(\d+)', w)
        if m:
            return self.level >= int(m.group(1))
        m = re.match(r'onquest (\d+)', w)
        if m:
            return int(m.group(1)) in self.log
        m = re.match(r'complete (\d+)', w)
        if m:
            q = int(m.group(1))
            return q in self.log or q in self.done  # assume objectives were done when the quest is held
        m = re.match(r'!onquest (\d+)', w)
        if m:
            return int(m.group(1)) not in self.log
        return True

    def run_guide(self, g, dungeon=False):
        lo, hi = g['levels']
        n = len(g['steps'])
        for i, st in enumerate(g['steps']):
            if not dungeon:
                est = lo + (hi - lo) * (i / max(1, n - 1)) + self.bias
                self.level = max(self.level, min(60.0, est))
                self.maybe_dungeons()
            if st['map']:
                self.zmap = st['map']
            if not applies_only(st, self.race, self.cls):
                continue
            if not all(self.holds(w) for w in st['when']):
                continue
            st = dict(st, map=getattr(self, 'zmap', None))
            for goal in st['goals']:
                self.goal(g, st, goal)

    def maybe_dungeons(self):
        for slug, mn, mx in self.dungeons:
            if slug in self.opened or self.level < mn or self.level > mx + 3:
                continue
            self.opened.add(slug)
            dg = self.gs.get('nood/' + slug)
            if dg:
                save = self.level
                self.run_guide(dg, dungeon=True)
                self.level = save

    def avail(self, q):
        """None when the quest can be taken now, else why not."""
        r = db.quest(q)
        if not r:
            return None
        pre_any = [p for p in r['pre'] if db.quest(p)]
        if pre_any and not any(p in self.done for p in pre_any):
            return 'needs one of %s handed in' % pre_any
        miss = [p for p in r['preAll'] if db.quest(p) and p not in self.done]
        if miss:
            return 'needs %s handed in' % miss
        return None

    def goal(self, g, st, goal):
        t, q = goal['t'], goal.get('q')
        if goal.get('place'):
            goal = dict(goal, place=re.sub(r'^The ', '', goal['place']))
        if t == 'accept' and q:
            if q in self.log or q in self.done:
                return
            why = self.avail(q)
            if why:
                if not goal['optional']:
                    self.f('E accept-prereq', g, st, 'accept %d %s: %s' % (q, title(q), why))
                return
            r = db.quest(q)
            if r and r.get('min') and r['min'] > self.level + 0.5 and not goal['optional']:
                self.f('W accept-level', g, st, 'accept %d %s: min level %d, about %.0f here' % (q, title(q), r['min'], self.level))
            self.log[q] = (g['file'], st['n'])
            if len(self.log) > 20:
                self.f('W log-full', g, st, '%d quests in the log' % len(self.log))
        elif t in ('complete', 'kill', 'collect', 'interact', 'use') and q:
            if q not in self.log and q not in self.done and not goal['optional']:
                if not any(w.endswith(' %d' % q) for w in st['when']):
                    self.f('E no-quest', g, st, '%s for %d %s, which is not in the log' % (t, q, title(q)))
        elif t == 'turnin' and q:
            if q in self.log:
                del self.log[q]
                self.done.add(q)
            elif q not in self.done and not goal['optional'] and not any(w.endswith(' %d' % q) for w in st['when']):
                self.f('E no-quest', g, st, 'turnin %d %s, which is not in the log' % (q, title(q)))
        elif t == 'getfp':
            self.fps.add(goal.get('place'))
            self.at = goal.get('place')
        elif t == 'fly':
            p = goal.get('place')
            here = CAPITAL.get(st.get('map')) or self.at
            if here:
                self.fps.add(here)  # flying from a flight master teaches its path
            self.at = p
            if p not in self.fps:
                self.f('E fly-unknown', g, st, 'fly "%s" before its flight path was learned' % p)
                self.fps.add(p)
        elif t == 'sethome':
            self.home = goal.get('place')
        elif t == 'hearth':
            p = goal.get('place')
            self.at = p
            if self.home and p != self.home:
                self.f('E hearth-wrong', g, st, 'hearth "%s" but the hearthstone is bound to "%s"' % (p, self.home))
        elif t == 'level':
            self.level = max(self.level, goal['level'])

    def finish(self):
        for q, (gf, n) in sorted(self.log.items(), key=lambda kv: kv[1]):
            self.findings.append(('W stranded', gf, n, 'accepted %d %s, never handed in' % (q, title(q))))


def title(q):
    r = db.quest(q)
    return r['title'] if r else '?'


def jumps(gs):
    out = []
    for g in gs.values():
        prev = None
        for st in g['steps']:
            if st['only']:
                continue
            pos = None
            for goal in st['goals']:
                if goal['t'] in ('fly', 'hearth'):
                    prev = None
                if 'xy' in goal and goal['xy'][2]:
                    pos = goal['xy']
                elif 'npc' in goal and goal['t'] in ('accept', 'turnin'):
                    pos = npc_xy(goal['npc'])
            if pos and prev and pos[2] == prev[2]:
                d = math.hypot(pos[0] - prev[0], pos[1] - prev[1])
                if d > 40:
                    out.append(('W jump', g['file'], st['n'], '%.0f map units on map %d from the step before' % (d, pos[2])))
            if pos:
                prev = pos
    return out


def static(gs, dungeons):
    """Order checks that do not depend on levels: along each race's path (every step that applies to the class,
    `when` ignored), does each objective / hand-in have an accept before it, and each accept its prerequisites?"""
    out = collections.Counter()
    for race, start in RACES.items():
        for cls in VALID[race]:
            path, g, lvl_guides = [], gs[start], []
            while g:
                lvl_guides.append(g)
                g = gs.get(g['next']) if g['next'] else None
            # dungeon guides go in where the leveling guides reach their offer level
            for g in lvl_guides:
                lo, hi = g['levels']
                n = len(g['steps'])
                for i, st in enumerate(g['steps']):
                    path.append((g, st))
                    lv = lo + (hi - lo) * (i / max(1, n - 1))
                    for slug, mn, mx in dungeons:
                        dg = gs.get('nood/' + slug)
                        if dg and mn <= lv and not any(x[0] is dg for x in path):
                            path.extend((dg, s2) for s2 in dg['steps'])
            acc, tin = {}, {}
            for k, (g, st) in enumerate(path):
                if not applies_only(st, race, cls):
                    continue
                gated = ' '.join(st['when'])
                for goal in st['goals']:
                    q = goal.get('q')
                    if not q:
                        continue
                    if goal['t'] == 'accept':
                        r = db.quest(q)
                        if r and not goal['optional'] and q not in acc:
                            anyof = [p for p in r['pre'] if db.quest(p)]
                            if anyof and not any(p in tin for p in anyof):
                                out[('E accept-before-prereq', g['file'], st['n'], 'accept %d %s, but none of %s is handed in earlier on the route'
                                     % (q, title(q), ['%d %s' % (p, title(p)) for p in anyof]), '%s %s' % (race, cls))] += 1
                            miss = [p for p in r['preAll'] if db.quest(p) and p not in tin]
                            if miss:
                                out[('E accept-before-prereq', g['file'], st['n'], 'accept %d %s, but %s are not handed in earlier on the route'
                                     % (q, title(q), ['%d %s' % (p, title(p)) for p in miss]), '%s %s' % (race, cls))] += 1
                        acc.setdefault(q, k)
                    elif goal['t'] in ('complete', 'kill', 'collect', 'interact', 'use', 'turnin'):
                        if q not in acc and not goal['optional'] and str(q) not in gated:
                            out[('E work-before-accept', g['file'], st['n'], '%s %d %s with no accept earlier on the route'
                                 % (goal['t'], q, title(q)), '%s %s' % (race, cls))] += 1
                        if goal['t'] == 'turnin':
                            tin.setdefault(q, k)
            for q, k in acc.items():
                if q not in tin:
                    g, st = path[k]
                    out[('W never-handed-in', g['file'], st['n'], 'accept %d %s, no hand-in anywhere later on the route' % (q, title(q)), '%s %s' % (race, cls))] += 1
    return out


def main():
    gs, dungeons = load()
    allf = collections.Counter()
    where = collections.defaultdict(set)
    for race, start in RACES.items():
        for cls in VALID[race]:
            for bias in (-2, 0, 2):
                s = Sim(gs, dungeons, race, cls, bias)
                g = gs[start]
                while g:
                    s.run_guide(g)
                    g = gs.get(g['next']) if g['next'] else None
                s.finish()
                for f in s.findings:
                    allf[f] += 1
                    where[f].add('%s %s %+d' % (race, cls, bias))
    for f in jumps(gs):
        allf[f] += 1
    for (kind, gf, n, msg, who), c in static(gs, dungeons).items():
        allf[(kind, gf, n, msg)] += c
        where[(kind, gf, n, msg)].add(who)
    keys = sorted(allf, key=lambda f: (f[0], f[1], f[2]))
    for f in keys:
        who = sorted(where[f])
        print('%-17s %-38s step %4d  %s   [%d sims%s]' % (f[0], f[1], f[2], f[3], len(who) or 1,
                                                       (': ' + ', '.join(who[:3]) + ('…' if len(who) > 3 else '')) if who else ''))


if __name__ == '__main__':
    main()
