#!/usr/bin/env python3
"""Check every Nood guide step against the game data (QuestieDB Forever, merged with its corrections), not against
the BalCon guide it was written from.

Data: /home/claude/qdb_forever.json, made from questie/questiedb `tools/export-forever.lua --include-authored`.

Per step, for each race and class that sees it (and three level profiles for what depends on levels):
  E race        a race the step is shown to cannot take the quest (or a race that can is left out)
  E class       same for classes
  E giver       accept from an NPC / object / item that does not start the quest
  E finisher    hand-in to an NPC / object that does not end the quest
  E target      kill / collect / interact on something that is not one of the quest's objectives
  E prereq      accept before the quest's prerequisites are handed in (preQuestSingle any / preQuestGroup all)
  E exclusive   two quests that exclude each other are both taken
  E no-quest    objective or hand-in for a quest not in the log
  W level       accept below the quest's required level (estimated level)
  W maxlevel    accept above the level the quest stops being offered at
  W skill       quest needs a profession
  W place       the guide's coordinates are far from every spawn of the giver / target in that zone
  W nogiver     accept with no giver written, while the data has a giver standing in the world (where to go)
  W stranded    accepted, never handed in
  W log-full    more than 20 quests in the log
  W revisit     the same NPC visited again soon after leaving it, with travel in between (could be merged)
"""
import os, re, sys, json, math, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify as V

D = json.load(open('/home/claude/qdb_forever.json'))
QD, ND, ID, OD = D['Quest'], D['Npc'], D['Item'], D['Object']
NSTART = collections.defaultdict(set)
for _k, _r in QD.items():
    _s = _r[1] if len(_r) > 1 and _r[1] else []
    for _n in ([x for x in _s[0] if x] if _s and _s[0] else []):
        NSTART[_n].add(int(_k))

RACEBIT = {'Orc': 2, 'Undead': 16, 'Tauren': 32, 'Troll': 128, 'Skyborne': 1 << 33}
CLASSBIT = {'Warrior': 1, 'Paladin': 2, 'Hunter': 4, 'Rogue': 8, 'Priest': 16, 'Shaman': 64, 'Mage': 128,
            'Warlock': 256, 'Druid': 1024}
UIMAP_AREA = {1411: 14, 1412: 215, 1413: 17, 1416: 36, 1417: 45, 1418: 3, 1419: 4, 1420: 85, 1421: 130, 1422: 28,
              1423: 139, 1424: 267, 1425: 47, 1426: 1, 1427: 51, 1428: 46, 1429: 12, 1430: 41, 1431: 10, 1432: 38,
              1433: 44, 1434: 33, 1435: 8, 1436: 40, 1437: 11, 1438: 141, 1439: 148, 1440: 331, 1441: 400, 1442: 406,
              1443: 405, 1444: 357, 1445: 15, 1446: 440, 1447: 16, 1448: 361, 1449: 490, 1450: 493, 1451: 1377,
              1452: 618, 1453: 1519, 1454: 1637, 1455: 1537, 1456: 1638, 1457: 1657, 1458: 1497}
AREA_UIMAP = {a: u for u, a in UIMAP_AREA.items()}


def f(row, i):
    return row[i] if row is not None and i < len(row) else None


def lst(v):
    if v is None:
        return []
    if isinstance(v, dict):
        return [x for _, x in sorted(((int(k), x) for k, x in v.items()))]
    return [x for x in v if x is not None]


def spawns(v):
    """-> {areaId: [(x, y), ...]}"""
    out = {}
    if isinstance(v, dict):
        items = ((int(k), x) for k, x in v.items())
    elif isinstance(v, list):
        items = ((i + 1, x) for i, x in enumerate(v) if x)
    else:
        return out
    for a, pts in items:
        if pts:
            out[a] = [(p[0], p[1]) for p in lst(pts) if p and len(p) >= 2 and p[0] is not None and p[0] >= 0]
    return out


def q(qid):
    return QD.get(str(qid))


def qname(qid):
    return f(q(qid), 0) or '?'


def starters(qid):
    s = f(q(qid), 1) or []
    return {'npc': set(lst(f(s, 0))), 'object': set(lst(f(s, 1))), 'item': set(lst(f(s, 2)))}


def finishers(qid):
    s = f(q(qid), 2) or []
    return {'npc': set(lst(f(s, 0))), 'object': set(lst(f(s, 1)))}


def objectives(qid):
    o = f(q(qid), 9) or []
    out = {'npc': set(), 'object': set(), 'item': set()}
    for e in lst(f(o, 0)):
        out['npc'].add(f(e, 0))
    for e in lst(f(o, 1)):
        out['object'].add(f(e, 0))
    for e in lst(f(o, 2)):
        out['item'].add(f(e, 0))
    for e in lst(f(o, 4)):
        for n in lst(f(e, 0)):
            out['npc'].add(n)
        if f(e, 1):
            out['npc'].add(f(e, 1))
    for e in lst(f(q(qid), 28)):  # extraObjectives: also accepted targets
        for ref in lst(f(e, 4)):
            if f(ref, 0) == 'monster':
                out['npc'].add(f(ref, 1))
    return out


def npc_spawns(n):
    return spawns(f(ND.get(str(n)), 6))


def obj_spawns(o):
    return spawns(f(OD.get(str(o)), 3))


def item_sources(i):
    r = ID.get(str(i))
    return set(lst(f(r, 1))), set(lst(f(r, 2)))


def near(xy, pts_by_area):
    """distance from guide (x, y, uiMap) to the nearest spawn in that zone; None when the data has none there"""
    x, y, m = xy
    a = UIMAP_AREA.get(m)
    if a is None or a not in pts_by_area or not pts_by_area[a]:
        return None
    return min(math.hypot(x - px, y - py) for px, py in pts_by_area[a])


def merge(*dicts):
    out = collections.defaultdict(list)
    for d in dicts:
        for a, pts in d.items():
            out[a] += pts
    return out


def target_spawns(qid, goal):
    """spawns of what the goal points at (or of all the quest's objectives)"""
    ob = objectives(qid)
    parts = []
    ids = ob['npc'] | set()
    for n in ob['npc']:
        parts.append(npc_spawns(n))
    for o in ob['object']:
        parts.append(obj_spawns(o))
    for i in ob['item']:
        npcs, objs = item_sources(i)
        for n in npcs:
            parts.append(npc_spawns(n))
        for o in objs:
            parts.append(obj_spawns(o))
    trig = f(q(qid), 8)
    if trig and f(trig, 1):
        parts.append(spawns(f(trig, 1)))
    return merge(*parts)


def where(kind, i):
    sp = npc_spawns(i) if kind == 'npc' else obj_spawns(i) if kind == 'object' else {}
    for a, pts in sp.items():
        if pts:
            return AREA_UIMAP.get(a, a), pts[0]
    return None


class Sim(V.Sim):
    def avail(self, qid):
        r = q(qid)
        if not r:
            return None
        group = lst(f(r, 11))
        single = lst(f(r, 12))
        miss = [p for p in group if q(p) and p not in self.done]
        if miss:
            return 'needs all of %s handed in' % ['%d %s' % (p, qname(p)) for p in miss]
        if single and not any(p in self.done for p in single if q(p)) and any(q(p) for p in single):
            return 'needs one of %s handed in' % ['%d %s' % (p, qname(p)) for p in single]
        bc = f(r, 26)
        if bc and (bc in self.done or bc in self.log):
            return 'breadcrumb for %d %s, which is taken already' % (bc, qname(bc))
        nxt = f(r, 21)
        if nxt and (nxt in self.done or nxt in self.log):
            return 'its next quest %d %s is taken already' % (nxt, qname(nxt))
        ex = [p for p in lst(f(r, 15)) if p in self.done or p in self.log]
        if ex:
            return 'excluded by %s (taken already)' % ['%d %s' % (p, qname(p)) for p in ex]
        return None

    def can_take(self, qid):
        r = q(qid)
        if not r or qid in self.log or qid in self.done or self.avail(qid):
            return False
        rm, cm = f(r, 5) or 0, f(r, 6) or 0
        if rm and not rm & RACEBIT[self.race]:
            return False
        if cm and not cm & CLASSBIT[self.cls]:
            return False
        return (f(r, 3) or 0) <= self.level + 0.5

    def visit(self, g, st, npc, t):
        """remember what this NPC could have given at this visit"""
        if not hasattr(self, 'visits'):
            self.visits, self.late = {}, []
        offers = {int(x) for x in NSTART.get(npc, ()) if self.can_take(int(x))}
        self.visits.setdefault(npc, []).append((g['file'], st['n'], offers, t))

    def goal(self, g, st, goal):
        t, qid = goal['t'], goal.get('q')
        if t in ('accept', 'turnin') and 'npc' in goal:
            if t == 'accept' and qid and hasattr(self, 'visits'):
                for (gf, n, offers, _) in self.visits.get(goal['npc'], []):
                    if gf == g['file'] and qid in offers and st['n'] - n > 3:
                        self.f('W late-accept', g, st, 'accept %d %s from %s could have been taken at step %d (same NPC, already available)'
                               % (qid, qname(qid), f(ND.get(str(goal['npc'])), 0), n))
                        break
            self.visit(g, st, goal['npc'], t)
        if t == 'accept' and qid and q(qid) and qid not in self.log and qid not in self.done:
            r = q(qid)
            why = self.avail(qid)
            if why:
                if not goal['optional']:
                    self.f('E prereq', g, st, 'accept %d %s: %s' % (qid, qname(qid), why))
                return
            lv = f(r, 3) or 0
            if lv and lv > self.level + 0.5 and not goal['optional']:
                self.f('W level', g, st, 'accept %d %s: needs level %d, about %.0f here' % (qid, qname(qid), lv, self.level))
            mx = f(r, 31)
            if mx and self.level > mx + 0.5:
                self.f('W maxlevel', g, st, 'accept %d %s: only offered up to level %d, about %.0f here' % (qid, qname(qid), mx, self.level))
            self.log[qid] = (g['file'], st['n'])
            if len(self.log) > 20:
                self.f('W log-full', g, st, '%d quests in the log' % len(self.log))
            return
        if t == 'accept':
            return
        if t in ('complete', 'kill', 'collect', 'interact', 'use') and qid:
            if qid not in self.log and qid not in self.done and not goal['optional']:
                if not any(w.endswith(' %d' % qid) for w in st['when']):
                    self.f('E no-quest', g, st, '%s for %d %s, which is not in the log' % (t, qid, qname(qid)))
            return
        if t == 'turnin' and qid:
            if qid in self.log:
                del self.log[qid]
                self.done.add(qid)
            elif qid not in self.done and not goal['optional'] and not any(w.endswith(' %d' % qid) for w in st['when']):
                self.f('E no-quest', g, st, 'turnin %d %s, which is not in the log' % (qid, qname(qid)))
            return
        V.Sim.goal(self, g, st, goal)

    def finish(self):
        for qid, (gf, n) in sorted(self.log.items(), key=lambda kv: kv[1]):
            self.findings.append(('W stranded', gf, n, 'accepted %d %s, never handed in' % (qid, qname(qid))))


def static_checks(gs):
    out = []
    for g in gs.values():
        for st in g['steps']:
            races_seen = [r for r in RACEBIT if any(V.applies_only(st, r, c) for c in V.VALID[r])]
            if g.get('race'):
                races_seen = [r for r in races_seen if r in g['race'] or (r == 'Undead' and 'Scourge' in g['race'])]
            for goal in st['goals']:
                qid, t = goal.get('q'), goal['t']
                if not qid:
                    continue
                r = q(qid)
                if not r:
                    if t == 'accept':
                        out.append(('W unknown', g['file'], st['n'], 'quest %d is not in the data' % qid))
                    continue
                if t == 'accept' and not goal['optional']:
                    rm = f(r, 5) or 0
                    if rm:
                        bad = [x for x in races_seen if not rm & RACEBIT[x]]
                        if bad:
                            out.append(('E race', g['file'], st['n'], 'accept %d %s: not offered to %s' % (qid, qname(qid), ', '.join(bad))))
                    cm = f(r, 6) or 0
                    if cm:
                        cls_seen = sorted({c for x in races_seen for c in V.VALID[x] if V.applies_only(st, x, c)})
                        bad = [c for c in cls_seen if not cm & CLASSBIT[c]]
                        if bad:
                            out.append(('E class', g['file'], st['n'], 'accept %d %s: not offered to %s' % (qid, qname(qid), ', '.join(bad))))
                    sk = f(r, 17)
                    if sk:
                        out.append(('W skill', g['file'], st['n'], 'accept %d %s: needs profession skill %s' % (qid, qname(qid), sk)))
                if t == 'accept':
                    s = starters(qid)
                    for kind in ('npc', 'object', 'item'):
                        if kind in goal and goal[kind] not in s[kind]:
                            if any(s.values()):
                                out.append(('E giver', g['file'], st['n'], 'accept %d %s from %s %d, but the data starts it from %s'
                                            % (qid, qname(qid), kind, goal[kind], {k: sorted(v) for k, v in s.items() if v})))
                    if not any(k in goal for k in ('npc', 'object', 'item')) and 'xy' not in goal:
                        placed = [(k, i, where(k, i)) for k in ('npc', 'object') for i in s[k]]
                        placed = [p for p in placed if p[2]]
                        if placed:
                            k, i, (m, pt) = placed[0]
                            out.append(('W nogiver', g['file'], st['n'], 'accept %d %s has no giver in the guide; the data: %s %d %s at %.1f,%.1f map %s'
                                        % (qid, qname(qid), k, i, f(ND.get(str(i)) if k == 'npc' else OD.get(str(i)), 0), pt[0], pt[1], m)))
                if t == 'turnin':
                    s = finishers(qid)
                    for kind in ('npc', 'object'):
                        if kind in goal and any(s.values()) and goal[kind] not in s[kind]:
                            out.append(('E finisher', g['file'], st['n'], 'turnin %d %s to %s %d, but the data ends it at %s'
                                        % (qid, qname(qid), kind, goal[kind], {k: sorted(v) for k, v in s.items() if v})))
                if t in ('kill', 'collect', 'interact'):
                    ob = objectives(qid)
                    m = re.match(r'(\d+)', goal['raw'])
                    tid = int(m.group(1)) if m else None
                    kind = {'kill': 'npc', 'collect': 'item', 'interact': 'object'}[t]
                    if tid and any(ob.values()) and tid not in ob[kind] and not (t == 'kill' and tid in ob['item']):
                        # a kill of a mob that drops the item objective is fine
                        drops = set()
                        for it in ob['item']:
                            drops |= item_sources(it)[0]
                        if not (t == 'kill' and tid in drops):
                            out.append(('E target', g['file'], st['n'], '%s %d for quest %d %s: not one of its objectives %s'
                                        % (t, tid, qid, qname(qid), {k: sorted(x for x in v if x) for k, v in ob.items() if v})))
                if t in ('kill', 'collect', 'interact', 'complete') and 'xy' in goal and goal['xy'][2]:
                    sp = target_spawns(qid, goal)
                    d = near(goal['xy'], sp)
                    if d is not None and d > 12:
                        out.append(('W place', g['file'], st['n'], '%s %d %s at %.1f,%.1f: nearest spawn in the data is %.0f map units away'
                                    % (t, qid, qname(qid), goal['xy'][0], goal['xy'][1], d)))
                    elif d is None and sp and UIMAP_AREA.get(goal['xy'][2]) and not any(a == UIMAP_AREA.get(goal['xy'][2]) for a in sp):
                        zones = sorted(AREA_UIMAP.get(a, a) for a in sp)
                        out.append(('W place', g['file'], st['n'], '%s %d %s on map %d: the data has its targets only on %s'
                                    % (t, qid, qname(qid), goal['xy'][2], zones[:4])))
    return out


def revisits(gs):
    """the same quest NPC twice within a few steps, with a different place in between"""
    out = []
    for g in gs.values():
        seen = {}
        last_pos = None
        for k, st in enumerate(g['steps']):
            for goal in st['goals']:
                if goal['t'] in ('accept', 'turnin') and 'npc' in goal:
                    n = goal['npc']
                    if n in seen and 2 <= k - seen[n][0] <= 6 and seen[n][1]:
                        out.append(('W revisit', g['file'], st['n'], 'npc %d %s again %d steps after step %d, %s in between'
                                    % (n, f(ND.get(str(n)), 0), k - seen[n][0], seen[n][0] + 1, seen[n][1])))
                    seen[n] = [k, None]
                elif goal['t'] in ('kill', 'collect', 'interact', 'complete', 'goto', 'fly', 'hearth'):
                    for n in seen:
                        if seen[n][1] is None and k - seen[n][0] <= 6:
                            seen[n][1] = goal['t'] + (' %s' % goal.get('q', goal.get('place', '')))
    return out


def main():
    gs, dungeons = V.load()
    allf = collections.Counter()
    who = collections.defaultdict(set)
    for race, start in V.RACES.items():
        for cls in V.VALID[race]:
            for bias in (-2, 0, 2):
                s = Sim(gs, dungeons, race, cls, bias)
                g = gs[start]
                while g:
                    s.run_guide(g)
                    g = gs.get(g['next']) if g['next'] else None
                s.finish()
                for x in s.findings:
                    allf[x] += 1
                    who[x].add('%s %s %+d' % (race, cls, bias))
    for x in static_checks(gs):
        allf[x] += 1
    seen = set()
    for (kind, gf, n, msg), c in sorted(allf.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0])):
        if (kind, gf, n, msg) in seen:
            continue
        seen.add((kind, gf, n, msg))
        w = sorted(who.get((kind, gf, n, msg), ()))
        print('%-2s %-10s %-38s step %4d  %s%s' % (kind[0], kind[2:], gf, n, msg, ('   [%d sims: %s]' % (len(w), ', '.join(w[:3]) + ('…' if len(w) > 3 else ''))) if w else ''))


if __name__ == '__main__':
    main()
