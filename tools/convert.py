# BalCon (Guidelime) -> Polestar community addon. Own converter; the output follows docs/PACK_FORMAT.md.
import re, sys, os, glob, collections, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psdata import DB, dist

SRC = '/home/claude/ebfks1/balcon_guidlime_horde_forever'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out'
PACK_ID = 'nood'
FOLDER = 'PolestarPack_Nood'
SRC_VERSION = '1.2.3'
VERSION = '1.0.0-test1'

db = DB()
db.zones['Stonetalon Mountains'] = 1442

GUIDES = [
    ('01_1-12_Durotar', '01-durotar', ['Orc', 'Troll'], 1411, 'Durotar'),
    ('02_1-12_Mulgore', '02-mulgore', ['Tauren'], 1412, 'Mulgore'),
    ('03_1-12_Tirisfal', '03-tirisfal', ['Scourge'], 1420, 'Tirisfal Glades'),
    ('04_1-12_Zephras', '04-zephras', ['Skyborne'], 2521, 'Zephras Isle'),
    ('05_12-25_BalCon', '05-12-25', None, 1454, 'Orgrimmar'),
    ('06_25-30_BalCon', '06-25-30', None, 1440, 'Ashenvale'),
    ('07_30-40_BalCon', '07-30-40', None, 1456, 'Thunder Bluff'),
    ('08_40-50_BalCon', '08-40-50', None, 1458, 'Undercity'),
    ('09_50-60_BalCon', '09-50-60', None, 1454, 'Orgrimmar'),
]
RACES = {'orc': 'Orc', 'troll': 'Troll', 'tauren': 'Tauren', 'undead': 'Scourge', 'skyborne': 'Skyborne'}
CLASSES = {c.lower(): c.upper() for c in ['Warrior', 'Paladin', 'Hunter', 'Rogue', 'Priest', 'Shaman', 'Mage', 'Warlock', 'Druid']}

# ---- BalCon's own level rule (00_AutoSkip.lua): quest level + 4 --------------------------------------
auto = open(SRC + '/00_AutoSkip.lua', encoding='utf-8').read()
MARGIN = int(re.search(r'G\.MARGIN = (\d+)', auto).group(1))
QLV = {int(a): int(b) for a, b in re.findall(r'\[(\d+)\]=(\d+)', re.search(r'G\.QLV = \{(.*?)\}\n', auto, re.S).group(1))}
KEEP = {int(a) for a in re.findall(r'\[(\d+)\]=true', re.search(r'G\.KEEP = \{(.*?)\}\n', auto, re.S).group(1))}
CLEAN = [(int(q), int(l)) for q, l in re.findall(r'\{q = (\d+), lvl = (\d+)', auto)]

def _base_gate(qid):
    if qid in KEEP or qid not in QLV:
        return None
    n = QLV[qid] + MARGIN
    return n if n <= 60 else None  # past the level cap the rule never leaves a quest out


# The level rule leaves out a quest the player has outlevelled, but not one that a later quest of the route needs
# (game data chains): "The Gordunni Scroll" stays while "Dark Ceremony" and "The Gordunni Orb" are still taken.
ROUTE_ACCEPTS = set()
for _p in glob.glob(SRC + '/0[5-9]_*_en.lua'):
    ROUTE_ACCEPTS |= {int(x) for x in re.findall(r'\[QA(\d+)', open(_p, encoding='utf-8').read())}
_DEPS = collections.defaultdict(set)


def _fill_deps():
    from psdata import DB as _DB
    _d = _DB()
    for _stem, _items in PATCHES.items():  # the lines the converter adds take part too (Test of Endurance, 1150)
        if _stem[:2] in ('05', '06', '07', '08', '09'):
            for _a, _lines in _items:
                for _l in (_lines if isinstance(_lines, list) else []):
                    ROUTE_ACCEPTS.update(int(x) for x in re.findall(r'\[QA(\d+)', _l[0]))
    for y in ROUTE_ACCEPTS:
        r = _d.quest(y)
        seen, todo = set(), list((r['pre'] + r['preAll']) if r else [])
        while todo:
            x = todo.pop()
            if x in seen:
                continue
            seen.add(x)
            _DEPS[x].add(y)
            rx = _d.quest(x)
            if rx:
                todo += rx['pre'] + rx['preAll']


_GATE = {}


def chain_gate(qid):
    if not _DEPS:
        _fill_deps()
    if qid not in _GATE:
        n = _base_gate(qid)
        for y in _DEPS.get(qid, ()):
            if n is None:
                break
            gy = _base_gate(y)
            n = None if gy is None else max(n, gy)
        _GATE[qid] = n
    return _GATE[qid]


TAG = re.compile(r'\[(QA|QT|QC|QS|OC|XP|GA|NX|Q|O|N|D|G|L|A|F|P|H|S|T|V|R)([^\]]*)\]')
COORD = re.compile(r'^\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*(.*)$')
IMPORTANT = re.compile(r'^\s*(──|==|★|\*|※|!|▶|>>)')

# What the official data build says differently from the addon's own tables (read from the lint log by tools/read_lint.py):
# objective order per quest {quest: {index here: index in the quest log}} and the ids the build does not know.
_ci = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ci_data.json')
CI = json.load(open(_ci)) if os.path.exists(_ci) else {}
OBJ_ORDER = {int(q): {int(a): b for a, b in m.items() if b} for q, m in CI.get('objorder', {}).items()}
UNKNOWN = {k: set(v) for k, v in CI.get('unknown', {}).items()}
# quest -> the quests the official data wants turned in before it is offered (from lint's prerequisite warnings)
PREREQ = {int(q): list(v) for q, v in CI.get('prereq', {}).items()}


def log_index(qid, mine):
    """The quest log's number of the objective this file's tables list as number `mine`."""
    return OBJ_ORDER.get(qid, {}).get(mine, mine)


ALL_RACES = ['Orc', 'Troll', 'Tauren', 'Scourge', 'Skyborne']
# Quests the official data (client race mask) offers to these races only; BalCon lists them for others.
RACE_ONLY = {98024: ['Skyborne']}
# Quests the official data offers to none of the races of the guide that lists them (lint: "not available to any race")
for _q in CI.get('race_blocked', []) if 'CI' in globals() else []:
    RACE_ONLY.setdefault(int(_q), [])

# Lines added to the BalCon source for this pack, each list placed before the first English line holding the anchor.
# They follow the order the game data (and Polestar's own guides) need: a prerequisite the route skipped, or the
# level a quest asks for. (English line, Korean line), in BalCon's own notation.
PATCHES = {
    '01_1-12_Durotar': [
        # Game data: Razor Hill's priest trainer Tai'jin gives Hex of Weakness 5654 (5655 is Var'jun's, in Mulgore);
        # the voidwalker quests Creature of the Void / The Binding are offered to Orcs only
        ('[QA5655 Hex of Weakness]', ('sub', '5655', '5654')), ('[QT5655 Hex of Weakness]', ('sub', '5655', '5654')),
        ('[QA1501 ', ('sub', '[A Warlock]', '[A Orc, Warlock]')), ('[QC1501 ', ('sub', '[A Warlock]', '[A Orc, Warlock]')),
        ('[QT1501 ', ('sub', '[A Warlock]', '[A Orc, Warlock]')), ('[QA1504 ', ('sub', '[A Warlock]', '[A Orc, Warlock]')),
        ('[QC1504 ', ('sub', '[A Warlock]', '[A Orc, Warlock]')), ('[QT1504 ', ('sub', '[A Warlock]', '[A Orc, Warlock]')),
        # Vile Familiars is a Warlock quest; its two hand-ins were listed for everyone
        ('[G42.6,69]Turn in [QT1485 Vile Familiars]', None),
        ('[G42.8,69.1]Turn in to the NPC next to him: [QT1499', None),
        ('Accept [QA1499 Vile Familiars][A Warlock]', [
            ('[G42.6,69]Turn in [QT1485 Vile Familiars][A Warlock]', '[G42.6,69]퀘스트 완료 [QT1485 악마의 하수인][A Warlock]'),
        ]),
        ('Accept [QA794 Burning Blade Medallion]', [
            ('[G42.8,69.1]Turn in to the NPC next to him: [QT1499 Vile Familiars][A Warlock]',
             '[G42.8,69.1]옆 NPC에게 퀘스트 완료: [QT1499 악마의 하수인][A Warlock]'),
        ]),
    ],
    '03_1-12_Tirisfal': [
        ('[QA98601', [
            ('[G30.9,66.1 Tirisfal Glades]Paladins need the zombie quest first. Turn in [QT363 Rude Awakening][A Undead, Paladin]',
             '[G30.9,66.1 Tirisfal Glades]성기사는 좀비 퀘스트를 먼저 끝내야 합니다. 퀘스트 완료: [QT363 각성의 시간][A Undead, Paladin]'),
            ('Accept [QA364 The Mindless Ones][A Undead, Paladin]',
             '퀘스트 수락: [QA364 얼빠진 좀비][A Undead, Paladin]'),
            ('Kill the zombies around the church: [QC364 The Mindless Ones][A Undead, Paladin]',
             '예배당 주변의 좀비를 처치하세요: [QC364 얼빠진 좀비][A Undead, Paladin]'),
            ('[G30.9,66.1 Tirisfal Glades]Turn in [QT364 The Mindless Ones][A Undead, Paladin]',
             '[G30.9,66.1 Tirisfal Glades]퀘스트 완료: [QT364 얼빠진 좀비][A Undead, Paladin]'),
        ]),
        ('[QA6395', [
            ("Grind to [XP3 level 3] (Marla's Last Wish needs level 3).",
             '사냥해서 레벨 [XP3 3]으로 올리세요 (말라의 마지막 소원은 3레벨부터 받을 수 있습니다).'),
        ]),
        ('[QA91208', [
            ('Grind to [XP4 level 4] (Coming to Terms needs level 4).[A Undead, Paladin]',
             '사냥해서 레벨 [XP4 4]로 올리세요 (현실 순응은 4레벨부터 받을 수 있습니다).[A Undead, Paladin]'),
        ]),
    ],
    '04_1-12_Zephras': [
        ('[QA92482', [
            ('Grind to [XP2 level 2] on the cirrusflies by the village (the class quests need level 2).',
             '마을 옆 구름벌레를 사냥해서 레벨 [XP2 2]로 올리세요 (직업 퀘스트는 2레벨부터 받을 수 있습니다).'),
        ]),
        ('[QA94978', [
            ('Grind to [XP10 level 10] (the class quests here need level 10).[A Hunter, Warrior, Druid, Shaman]',
             '사냥해서 레벨 [XP10 10]으로 올리세요 (여기 직업 퀘스트는 10레벨부터 받을 수 있습니다).[A Hunter, Warrior, Druid, Shaman]'),
        ]),
        ('[QA92703', [
            ('Accept [QA92693 Standing Our Ground] (Aamelia Windfield)[G46.6,81.8Zephras Isle]',
             '수락: [QA92693 Standing Our Ground] (아멜리아 윈드필드)[G46.6,81.8Zephras Isle]'),
            ("[G46.6,81.8Zephras Isle]Tell Aamelia you're ready, then defeat the attackers: [QC92693]",
             '[G46.6,81.8Zephras Isle]아멜리아에게 준비됐다고 말한 뒤 습격자들을 처치하세요: [QC92693]'),
            ('Turn in [QT92693 Standing Our Ground] (Aamelia Windfield)[G46.6,81.8Zephras Isle]',
             '완료: [QT92693 Standing Our Ground] (아멜리아 윈드필드)[G46.6,81.8Zephras Isle]'),
        ]),
    ],
    '05_12-25_BalCon': [
        # Watching the Roads needs Dalaran's Intentions (game data), a chain the guide does not do
        ('[QA95981 ', None), ('[QC95981 ', None), ('[QT95981 ', None),
        # Orc/Troll/Undead reach this from Orgrimmar on foot: the Crossroads and Camp Taurajo flight paths and the
        # Crossroads hearth (the guide hearths there after the Ruins of Lordaeron) were only in the optional Barrens part
        ('[F Thunder Bluff]Fly to Thunder Bluff (no flight path yet', [
            ('[G51.4,30.2 The Barrens]On the way to Thunder Bluff, stop at the Crossroads and discover the [P The Crossroads] flight path (skipped automatically if you already have it).[OC]',
             '[G51.4,30.2 The Barrens]썬더 블러프 가는 길에 크로스로드에 들러 [P 크로스로드] 비행 지점을 발견하세요 (이미 있으면 저절로 넘어갑니다).[OC]'),
            ('[G52,29.8 The Barrens]Set your Hearthstone to [S The Crossroads] with the innkeeper (you hearth back here after the Ruins of Lordaeron).',
             '[G52,29.8 The Barrens]여관주인에게 [S 크로스로드]를 귀환 장소로 설정하세요 (로데론의 폐허 뒤 귀환석으로 돌아옵니다).'),
            ('[G44.4,59 The Barrens]Going south on the main road, discover the [P Camp Taurajo] flight path.[A Undead, Orc, Troll][OC]',
             '[G44.4,59 The Barrens]남쪽 큰길로 내려가며 [P 타우라조 야영지] 비행 지점을 발견하세요.[A Undead, Orc, Troll][OC]'),
        ]),
    ],
    '08_40-50_BalCon': [
        # Forever's Mudsprocket trio (Drazzit Dripvalve / Gizzix Grimegurgle, 41,75.7; level 44, 3,750 XP each in the
        # web quest data): whelps, shed scales and Wyrmtail all in the Wyrmbog, the same ground as Army of the Black
        # Dragon / Identifying the Brood. Polestar's Dustwallow guide takes them; turned in on the way to the strongbox.
        ('[G46.4,66.4 Dustwallow Marsh]Kill the dragons to complete: [QC1168', [
            ('[G41,75.7 Dustwallow Marsh]Keep going south to Mudsprocket and accept from Drazzit Dripvalve: [QA98205 Whelps are the Worst!] (new in Forever)',
             '[G41,75.7 Dustwallow Marsh]남쪽 고블린 마을(41,75.7)로 가서 Drazzit Dripvalve에게 퀘스트 수락: [QA98205 Whelps are the Worst!] (포에버 신규)'),
            ('[G41,75.7 Dustwallow Marsh]Accept from Drazzit Dripvalve: [QA98215 Dragon Scales, Post Burnt Tails] (new in Forever)',
             '[G41,75.7 Dustwallow Marsh]Drazzit Dripvalve에게 퀘스트 수락: [QA98215 Dragon Scales, Post Burnt Tails] (포에버 신규)'),
            ('[G41,75.7 Dustwallow Marsh]Accept from Gizzix Grimegurgle: [QA98231 Active Ingredient] (new in Forever)',
             '[G41,75.7 Dustwallow Marsh]Gizzix Grimegurgle에게 퀘스트 수락: [QA98231 Active Ingredient] (포에버 신규)'),
            ('[G45.4,76.3 Dustwallow Marsh]In the Wyrmbog, kill Searing Hatchlings and Whelps: [QC98205 Whelps are the Worst!]',
             '[G45.4,76.3 Dustwallow Marsh]용의 늪에서 갓 부화한 화염 새끼용·화염 새끼용을 처치하세요: [QC98205 Whelps are the Worst!]'),
            ('[G44,78.2 Dustwallow Marsh]Pick up the shed dragon scales on the ground (the whelps drop them too): [QC98215 Dragon Scales, Post Burnt Tails]',
             '[G44,78.2 Dustwallow Marsh]바닥의 떨어진 어두운 용비늘을 주우세요 (새끼용도 떨어뜨립니다): [QC98215 Dragon Scales, Post Burnt Tails]'),
            ('[G46.2,80.2 Dustwallow Marsh]Pick the Wyrmtail plants around the bog: [QC98231 Active Ingredient]',
             '[G46.2,80.2 Dustwallow Marsh]늪 곳곳의 용꼬리를 채집하세요: [QC98231 Active Ingredient]'),
        ]),
        ('[G36.6,69.6 Dustwallow Marsh]Get the strongbox', [
            ('[G41,75.7 Dustwallow Marsh]Turn in at Mudsprocket: [QT98205 Whelps are the Worst!]',
             '[G41,75.7 Dustwallow Marsh]고블린 마을로 돌아가 퀘스트 완료: [QT98205 Whelps are the Worst!]'),
            ('[G41,75.7 Dustwallow Marsh]Turn in: [QT98215 Dragon Scales, Post Burnt Tails]',
             '[G41,75.7 Dustwallow Marsh]퀘스트 완료: [QT98215 Dragon Scales, Post Burnt Tails]'),
            ('[G41,75.7 Dustwallow Marsh]Turn in: [QT98231 Active Ingredient]',
             '[G41,75.7 Dustwallow Marsh]퀘스트 완료: [QT98231 Active Ingredient]'),
        ]),
        # Boss Tho'grun stands at Camp Cagg in the southwest (game data), not in the southeast
        ("[G62,72 Badlands]*Find* and kill Boss Tho'grun", ('sub', '[G62,72 Badlands]', '[G12.6,75.5 Badlands]')),
    ],
    '09_50-60_BalCon': [
        # Forever's Azshara quests on BalCon's Azshara loop (Polestar's Felwood/Azshara guide takes them; web quest XP):
        # Long Walks on the Beach (Izvi Gildfizz, Valormok; 4,900) - fragments from the burrowers and sand on the Shattered
        # Strand, where the naga are; Blue Gold (Izvi; 3,950) - the wand from the Blood Elf Arcanists; Seals of the
        # Sin'dorei (the tome by the Betrayed altar, after Betrayed; 5,250) - the three officers of the same camp;
        # The Legashi Threat (Ekkal, 42,38.9 on the way; 5,250) - the satyrs east of Kim'jael's camp.
        ('[G22,49.6 Azshara]Discover the flight path', [
            ('[G22.5,51.9 Azshara]Accept from Izvi Gildfizz: [QA91568 Long Walks on the Beach] (new in Forever)',
             '[G22.5,51.9 Azshara]Izvi Gildfizz에게 퀘스트 수락: [QA91568 Long Walks on the Beach] (포에버 신규)'),
            ('[G22.5,51.9 Azshara]Accept from Izvi Gildfizz: [QA91569 Blue Gold] (new in Forever)',
             '[G22.5,51.9 Azshara]Izvi Gildfizz에게 퀘스트 수락: [QA91569 Blue Gold] (포에버 신규)'),
        ]),
        ('Kill hippogryphs on the way to get *2 feathers*', [
            ('[G42,38.9 Azshara]On the way northeast, accept from Ekkal: [QA86746 The Legashi Threat] (new in Forever)',
             '[G42,38.9 Azshara]북동쪽으로 가는 길에 Ekkal에게 퀘스트 수락: [QA86746 The Legashi Threat] (포에버 신규)'),
        ]),
        ('[G57,30.6 Azshara]Complete the quest: [QC3505', [
            ('[G61,20.5 Azshara]East of the camp, kill Legashi satyrs, rogues and hellcallers: [QC86746 The Legashi Threat]',
             '[G61,20.5 Azshara]야영지 동쪽에서 레가쉬 사티로스·도적·지옥소환사를 처치하세요: [QC86746 The Legashi Threat]'),
        ]),
        ('[G53.4,21.8 Azshara]Turn in [QT3601', [
            ("[G59.5,31.3 Azshara]By the altar, accept from the Sin'dorei Tome of Summoning: [QA91497 Seals of the Sin'dorei] (new in Forever)",
             "[G59.5,31.3 Azshara]제단 옆 신도레이 소환서에서 퀘스트 수락: [QA91497 Seals of the Sin'dorei] (포에버 신규)"),
            ("[G67,28 Azshara]In the blood elf camp east of the altar, kill Magister Hawkhelm (57,28), Lieutenant Suncrest (67,27.6) and Ranger Lydrea (70.4,29.6) for their seals: [QC91497 Seals of the Sin'dorei]",
             "[G67,28 Azshara]제단 동쪽 블러드 엘프 야영지에서 Magister Hawkhelm(57,28)·Lieutenant Suncrest(67,27.6)·Ranger Lydrea(70.4,29.6)를 처치해 인장을 모으세요: [QC91497 Seals of the Sin'dorei]"),
            ('[G68.8,29.1 Azshara]Kill Blood Elf Arcanists in the same camp for the wand: [QC91569 Blue Gold]',
             '[G68.8,29.1 Azshara]같은 야영지의 블러드 엘프 비전술사를 잡아 마나흡수 마법봉을 얻으세요: [QC91569 Blue Gold]'),
            ("[G59.5,31.3 Azshara]Turn in at the tome: [QT91497 Seals of the Sin'dorei]",
             "[G59.5,31.3 Azshara]소환서에 퀘스트 완료: [QT91497 Seals of the Sin'dorei]"),
        ]),
        ('[G45,37 Azshara]Find the Shattered Strand', [
            ('[G42,38.9 Azshara]Turn in to Ekkal: [QT86746 The Legashi Threat]',
             '[G42,38.9 Azshara]Ekkal에게 퀘스트 완료: [QT86746 The Legashi Threat]'),
        ]),
        ('Kill naga to finish collecting the *rune*', [
            ('[G46,54 Azshara]On the Shattered Strand, kill Makrinni Burrowers and dig the Loose Sand for the fragments: [QC91568 Long Walks on the Beach]',
             '[G46,54 Azshara]부서진 해안에서 마크리니 굴파기를 잡고 느슨한 모래를 파서 명가 보물 조각을 모으세요: [QC91568 Long Walks on the Beach]'),
        ]),
        ('[G22.3,51.5 Azshara]Turn in [QT3506', [
            ('[G22.5,51.9 Azshara]Turn in to Izvi Gildfizz: [QT91568 Long Walks on the Beach]',
             '[G22.5,51.9 Azshara]Izvi Gildfizz에게 퀘스트 완료: [QT91568 Long Walks on the Beach]'),
            ('[G22.5,51.9 Azshara]Turn in to Izvi Gildfizz: [QT91569 Blue Gold]',
             '[G22.5,51.9 Azshara]Izvi Gildfizz에게 퀘스트 완료: [QT91569 Blue Gold]'),
        ]),
        # Forever's Felwood quests on the Silver Heart run: A Sampling of Putrescence (Kelek Skykeeper, Emerald Sanctuary;
        # 5,650 XP) - organs from the same bears and wolves; Stag Lord's Bauble - the Statue of Malorne at 42.1,47.3 on the
        # way north, handed in to Winna Hazzard by the Bloodvenom flight master.
        ('[G49,27 Felwood]Kill Irontree', [
            ('[G51.1,81.8 Felwood]Accept from Kelek Skykeeper: [QA86577 A Sampling of Putrescence] (new in Forever)',
             '[G51.1,81.8 Felwood]켈레크 스카이키퍼에게 퀘스트 수락: [QA86577 A Sampling of Putrescence] (포에버 신규)'),
            ("[G42.1,47.3 Felwood]On the way north, click the Statue of Malorne: [QA86612 Stag Lord's Bauble] (new in Forever)",
             "[G42.1,47.3 Felwood]북쪽으로 가는 길에 말로른 석상을 클릭해 퀘스트 수락: [QA86612 Stag Lord's Bauble] (포에버 신규)"),
        ]),
        ('[G51.2,81.6 Felwood]Back at the Emerald Sanctuary', [
            ('[G57,19 Felwood]The same bears and wolves give the organs: [QC86577 A Sampling of Putrescence]',
             '[G57,19 Felwood]같은 곰·늑대에게서 부패한 곰 장기·부패한 늑대 장기를 모으세요: [QC86577 A Sampling of Putrescence]'),
        ]),
        ('Accept [QA4005 Aquementas]', [
            ('[G51.1,81.8 Felwood]Turn in to Kelek Skykeeper: [QT86577 A Sampling of Putrescence]',
             '[G51.1,81.8 Felwood]켈레크 스카이키퍼에게 퀘스트 완료: [QT86577 A Sampling of Putrescence]'),
        ]),
        ('[G34.4,53.8 Felwood][F Gadgetzan]', [
            ("[G34.2,52.3 Felwood]Turn in to Winna Hazzard: [QT86612 Stag Lord's Bauble]",
             "[G34.2,52.3 Felwood]위나 해저드에게 퀘스트 완료: [QT86612 Stag Lord's Bauble]"),
        ]),
        # Forever's Uncanny Crystal (Torwa Pathfinder; level 55, 5,650 XP in the web quest data): one Damaged Blue Crystal
        # at 66.2,75.1, a few steps from Torwa. Taken and turned in with The Fare of Lar'korwi (Polestar's Un'Goro guide).
        ("Accept [QA4289 The Apes of Un'Goro]", [
            ("Accept [QA87492 Uncanny Crystal] (new in Forever)", "퀘스트 수락: [QA87492 Uncanny Crystal] (포에버 신규)"),
            ('[G66.2,75.1 Un\'Goro Crater]Just west of Torwa, click the Damaged Blue Crystal: [QC87492 Uncanny Crystal]',
             '[G66.2,75.1 Un\'Goro Crater]토르와 바로 서쪽의 손상된 파란색 수정을 클릭하세요: [QC87492 Uncanny Crystal]'),
        ]),
        ("Accept [QA4291 The Scent of Lar'korwi]", [
            ("Turn in [QT87492 Uncanny Crystal]", "퀘스트 완료: [QT87492 Uncanny Crystal]"),
        ]),
        # Blackrock Depths in two runs (game data): everything that can be done before the Emperor in the first run at
        # 54-55, its pick-ups made before going in (Pyron in the quarry outside the door, Flame Crest's Ribbly and Heart of
        # the Mountain, the Kargath follow-ups); Thrall in between; the Emperor and the officials in the second run at 58.
        # BalCon went in three times (quarry + dwarves, then Gor'shak / Incendius, then Ribbly / Heart / Emperor).
        ('[G65.2,23.9 Burning Steppes]Accept from Maxwort Uberglint', None),
        ('[G66.1,21.9 Burning Steppes]Turn in to Yuka Screwspigot: [QT4324', None),
        ('[G66.1,21.9 Burning Steppes]Then accept from Yuka Screwspigot', None),
        ('Kill Ribbly Screwspigot in the Grim Guzzler kitchen', None),
        ('Find the Heart of the Mountain in the Vault', None),
        ('== Blackrock Depths 2nd run turn-ins ==', ('cut', '[G65.2,23.9 Burning Steppes]Turn in to Maxwort Uberglint')),
        ('Kill Emperor Dagran Thaurissan', [
            ('Kill the high-ranking Dark Iron officials: [QC4082 KILL ON SIGHT: High Ranking Dark Iron Officials]',
             '검은무쇠단 고위 관리들을 처치하세요: [QC4082 죽음의 본보기: 검은무쇠단 고위 관리]'),
        ]),
        ("[G5.8,47.5 Badlands]Turn in to Warlord Goretooth: [QT4903", [
            ('[G5.8,47.5 Badlands]Turn in to Warlord Goretooth: [QT4082 KILL ON SIGHT: High Ranking Dark Iron Officials]',
             '[G5.8,47.5 Badlands]장군 고어투스에게 퀘스트 완료: [QT4082 죽음의 본보기: 검은무쇠단 고위 관리]'),
        ]),
        ('[F Thorium Point]Fly to Thorium Point.[OC]', ('cut', '! One more run (optional)')),
        ('>> Next dungeon: Lower Blackrock Spire', [
            ('[F Thorium Point]Fly to Thorium Point.[OC]',
             '[F 토륨 조합 거점]으로 비행하세요.[OC]'),
            ("[G34.8,83.9 Searing Gorge]Go south into Blackrock Mountain and follow the chains down to the quarry in front of the Blackrock Depths door (don't go in yet).[OC]",
             '[G34.8,83.9 Searing Gorge]남쪽 검은바위 산 안쪽으로 가서 사슬을 따라 검은바위 나락 문 앞 채석장까지 내려가세요 (던전 문은 아직 지나지 않습니다).[OC]'),
            ('Kill Overmaster Pyron in the quarry, outside the dungeon door: [QC3906 Disharmony of Flame]',
             '던전 문 밖 채석장의 감독관 파이론을 처치하세요: [QC3906 화염의 부조화]'),
            ('[G65.6,24.2 Burning Steppes]Leave Blackrock Mountain by the north exit and go east to Flame Crest; discover the flight path: [P Flame Crest][OC]',
             '[G65.6,24.2 Burning Steppes]검은바위 산 북쪽 출구로 나가 동쪽 화염 마루로 가서 새로운 비행 지점을 발견하세요: [P 화염 마루][OC]'),
            ('[G66.1,21.9 Burning Steppes]Turn in to Yuka Screwspigot: [QT4324 Yuka Screwspigot]',
             '[G66.1,21.9 Burning Steppes]유카 스크류스피곳에게 퀘스트 완료: [QT4324 유카 스크류스피곳]'),
            ('[G66.1,21.9 Burning Steppes]Then accept from Yuka Screwspigot (or get it shared): [QA4136 Ribbly Screwspigot] (Blackrock Depths run)',
             '[G66.1,21.9 Burning Steppes]이어서 유카 스크류스피곳에게 퀘스트 수락 (또는 파티원에게 공유받기): [QA4136 리블리 스크류스피곳] (이번 검은바위 나락에서)'),
            ('[G65.2,23.9 Burning Steppes]Accept from Maxwort Uberglint (or get it shared): [QA4123 The Heart of the Mountain] (Blackrock Depths run)',
             '[G65.2,23.9 Burning Steppes]맥스워트 우버글린트에게 퀘스트 수락 (또는 파티원에게 공유받기): [QA4123 산의 정수] (이번 검은바위 나락에서)'),
            ('[F Kargath]Fly to Kargath.[OC]',
             '[F 카르가스]로 비행하세요.[OC]'),
            ('[G3.3,48.3 Badlands]Turn in to Thunderheart: [QT3906 Disharmony of Flame] — *Reward chain',
             '[G3.3,48.3 Badlands]썬더하트에게 퀘스트 완료: [QT3906 화염의 부조화] — ★보상 연계'),
            ('[G3.3,48.3 Badlands]Then accept from Thunderheart (or get it shared): [QA3907 Disharmony of Fire]',
             '[G3.3,48.3 Badlands]이어서 썬더하트에게 퀘스트 수락 (또는 파티원에게 공유받기): [QA3907 불의 부조화]'),
            ("[G6,47.7 Badlands]Accept from Galamav the Marksman (or get it shared): [QA3981 Commander Gor'shak] (Commander Gor'shak inside — start of Thrall's *reward chain)",
             '[G6,47.7 Badlands]명사수 갈라마브에게 퀘스트 수락 (또는 파티원에게 공유받기): [QA3981 사령관 고르샤크] (던전 안 사령관 고르샤크 — 스랄 ★보상 연계의 시작)'),
            ('[G2.9,47.8 Badlands]Accept from Shadowmage Vivian Lagrave (or get it shared): [QA7201 The Last Element]',
             '[G2.9,47.8 Badlands]어둠마법사 비비안 라그레이브에게 퀘스트 수락 (또는 파티원에게 공유받기): [QA7201 마지막 원소]'),
            ('! Everything for the first run is in your log now: one run does it all (the Emperor waits for the second run at level 58). (click to close)[O]',
             '※ 1차 런에 필요한 퀘스트를 모두 받았습니다: 한 번에 끝냅니다 (제왕은 58레벨 2차 런에서). (확인했으면 눌러 닫기)[O]'),
            ('[F Thorium Point]Fly back to Thorium Point and meet your group.[OC]',
             '[F 토륨 조합 거점]으로 다시 비행해 파티와 만나세요.[OC]'),
            ('[G34.8,83.9 Searing Gorge]Go down the chains past the quarry and enter Blackrock Depths with your group.[OC]',
             '[G34.8,83.9 Searing Gorge]사슬을 따라 채석장을 지나 파티와 함께 검은바위 나락에 입장하세요.[OC]'),
            ('Kill the Dark Iron dwarves: [QC4081 KILL ON SIGHT: Dark Iron Dwarves]',
             '검은무쇠단 드워프를 처치하세요: [QC4081 죽음의 본보기: 검은무쇠단 드워프]'),
            ("Turn in to Commander Gor'shak in the prison block: [QT3981 Commander Gor'shak] — *Reward chain · Dungeon prereq (Blackrock Depths)",
             '감옥 구역 사령관 고르샤크에게 퀘스트 완료: [QT3981 사령관 고르샤크] — ★보상 연계 · ◆던전 선행(검은바위 나락)'),
            ('Then accept: [QA3982 What Is Going On?] — *Reward chain',
             '이어서 퀘스트 수락: [QA3982 사태 파악] — ★보상 연계'),
            ("Hold off the guards and protect Gor'shak: [QC3982 What Is Going On?]",
             '몰려오는 경비병들을 막으며 고르샤크를 지키세요: [QC3982 사태 파악]'),
            ("Turn in to Gor'shak: [QT3982 What Is Going On?] — *Reward chain",
             '고르샤크에게 퀘스트 완료: [QT3982 사태 파악] — ★보상 연계'),
            ('Then accept (report to Thrall): [QA4001 What Is Going On?] — *Reward chain',
             '이어서 퀘스트 수락 (스랄에게 보고): [QA4001 사태 파악] — ★보상 연계'),
            ('Talk to Kharan Mighthammer in the next cell about the princess: [QC4001 What Is Going On?]',
             '옆 감방의 카란 마이트해머와 대화해 공주 이야기를 들으세요: [QC4001 사태 파악]'),
            ('Kill Lord Incendius and take the information he drops: [QC3907 Disharmony of Fire]',
             '불의군주 인센디우스를 처치하고 정보를 챙기세요: [QC3907 불의 부조화]'),
            ('Collect 10 Essence of the Elements from golems and golem makers: [QC7201 The Last Element]',
             '골렘·골렘 제작자에게서 원소의 정수 10개를 모으세요: [QC7201 마지막 원소]'),
            ('Find the Lost Thunderbrew Recipe in the Grim Guzzler tavern: [QC4134 Lost Thunderbrew Recipe]',
             '술집 그림 거즐러에서 잃어버린 썬더브루 제조법을 찾으세요: [QC4134 잃어버린 썬더브루 제조법]'),
            ('Kill Ribbly Screwspigot in the Grim Guzzler and take his head: [QC4136 Ribbly Screwspigot]',
             '그림 거즐러의 리블리 스크류스피곳을 처치하고 머리를 챙기세요: [QC4136 리블리 스크류스피곳]'),
            ('Find the Heart of the Mountain in the Vault (the vault must be opened): [QC4123 The Heart of the Mountain][O]',
             '금고 구역에서 산의 정수를 찾으세요 (금고를 열어야 합니다): [QC4123 산의 정수][O]'),
            ('== 1st run turn-ins == [G65.6,24.2 Burning Steppes]Leave through the north exit of Blackrock Mountain and go to Flame Crest.[OC]',
             '── 1차 보고 ── [G65.6,24.2 Burning Steppes]검은바위 산 북쪽 출구로 나가 화염 마루로 가세요.[OC]'),
            ('[G66.1,21.9 Burning Steppes]Turn in to Yuka Screwspigot: [QT4136 Ribbly Screwspigot]',
             '[G66.1,21.9 Burning Steppes]유카 스크류스피곳에게 퀘스트 완료: [QT4136 리블리 스크류스피곳]'),
            ('[G65.2,23.9 Burning Steppes]Turn in to Maxwort Uberglint: [QT4123 The Heart of the Mountain][O]',
             '[G65.2,23.9 Burning Steppes]맥스워트 우버글린트에게 퀘스트 완료: [QT4123 산의 정수][O]'),
            ('[F Kargath]Fly to Kargath.[OC]',
             '[F 카르가스]로 비행하세요.[OC]'),
            ('[G3.3,48.3 Badlands]Turn in to Thunderheart: [QT3907 Disharmony of Fire]',
             '[G3.3,48.3 Badlands]썬더하트에게 퀘스트 완료: [QT3907 불의 부조화]'),
            ('[G2.9,47.8 Badlands]Turn in to Shadowmage Vivian Lagrave: [QT7201 The Last Element]',
             '[G2.9,47.8 Badlands]어둠마법사 비비안 라그레이브에게 퀘스트 완료: [QT7201 마지막 원소]'),
            ('[G2.9,47.8 Badlands]Turn in to Shadowmage Vivian Lagrave: [QT4134 Lost Thunderbrew Recipe]',
             '[G2.9,47.8 Badlands]어둠마법사 비비안 라그레이브에게 퀘스트 완료: [QT4134 잃어버린 썬더브루 제조법]'),
            ('[G5.8,47.5 Badlands]Turn in to Warlord Goretooth: [QT4081 KILL ON SIGHT: Dark Iron Dwarves]',
             '[G5.8,47.5 Badlands]장군 고어투스에게 퀘스트 완료: [QT4081 죽음의 본보기: 검은무쇠단 드워프]'),
            ('[G3.9,46.7 Badlands]Then click KILL ON SIGHT to accept (or get it shared): [QA4082 KILL ON SIGHT: High Ranking Dark Iron Officials] (the board next to it — 2nd run)',
             '[G3.9,46.7 Badlands]이어서 사살 지령 — 클릭해 퀘스트 수락 (또는 파티원에게 공유받기): [QA4082 죽음의 본보기: 검은무쇠단 고위 관리] (옆 게시판 — 2차 런에서)'),
        ]),
        ('[QA5213 ', None),  # The Active Agent: "next run" — no later run in the guide, it would sit in the log
    ],
    '06_25-30_BalCon': [
        # Dun Garok (Battle of Hillsbrad part 6) is left out since 1.0.18: elites 28-32 for little XP, and groups are hard
        # to find (user 12-11)
        ('Then accept from High Executor Darthalia: [QA541 Battle of Hillsbrad]', None),
        # Dalaran moves to the 30-40 Hillsbrad visit after the Scarlet Monastery (user, 12-03): its quests need level 30
        # and Hillsbrad alone ends short of it; 30-40 comes back to Tarren Mill and the Dalaran outskirts anyway
        ('== Dalaran prep == ', None), ('[QA96988 Source of Power]', None),
        ('== Hillsbrad Foothills (right after picking up the Dalaran quests) ==', None),
        ('* Dalaran — Lv30.1', ('cut', '[QT545 Dalaran Patrols]')),
        ('[QT96988 Source of Power]', None),
        # Thousand Needles moves to the start of 30-40 (user, 12-02): Freewind Post is done once, with the Test of Endurance and Strength the
        # Scarlet Monastery tab would otherwise send you back for
        ('! Order changed: since you hearthed to Orgrimmar', None),
        ('[G45.2,63.8 Orgrimmar][F Camp Taurajo]Fly to Camp Taurajo.', None),
        ('[G32,22 Thousand Needles]Go to the Great Lift', None), ('[G45.6,50.6 Thousand Needles]Go to Freewind Post', None),
        ('Discover the [P Freewind Post] flight path.', None), ('[QA98069 ', None), ('[QA98070 ', None),
        ('[QA1149 Test of Faith]', None), ('[QT1149 Test of Faith]', None), ('Also check these spots for eggs.', None),
        ('[QC98070 ', None), ('[QC98069 ', None), ('[G12,32 Thousand Needles]Go to the Roguefeather Den', None),
        ('[QA4770 ', None), ('[QC4770 ', None), ('[QT4770 ', None), ('[QT98069 ', None), ('[QT98070 ', None),
        ('[F Orgrimmar]Fly to Orgrimmar.[OC]', None),
    ],
    '07_30-40_BalCon': [
        # The Dun Garok elite trio is left out (user 12-11: elites for little XP, hard to find a group): Humbert's Sword,
        # the dwarves and Captain Ironhill, and the Tarren Mill / Undercity hand-ins after Arathi. Hammerfall flies
        # straight to Undercity for the zeppelin to Stranglethorn.
        ('Accept from Deathguard Humbert: [QA547', None),
        ('*Dun Garok elite trio', None),
        ('Kill Captain Ironhill: [QC541', None),
        ('Kill dwarves to complete: [QC541', None),
        ("Humbert's Sword drops randomly", None),
        ('[F Tarren Mill]Fly to Tarren Mill.[OC]', ('cut', 'turn in to Varimathras: [QT550')),
        ("[G61.9,59.1 Tirisfal Glades]Take the zeppelin to Stranglethorn Vale (Grom'gol)", [
            ('[F Undercity]Fly to Undercity.[OC]', '[F 언더시티]로 비행하세요.[OC]'),
        ]),
        # Test of Lore and the Shimmering Flats (user, 12-07): after the Graveyard and the Library (about 34) the Test of
        # Lore goes back to Undercity, next to the Monastery; the Orc, Troll and Tauren who hand the Compendium in at
        # Thunder Bluff go now (BalCon leaves it to the 40-50 pass) and take the Mirage Raceway's quests on the way
        # (Polestar's 30-40/02 order; 30-33, full XP only until about 35, and no later visit fits them), then back
        # to Tarren Mill. Nesingwary's crate goes to his Stranglethorn camp, on the route.
        ('Kill Houndmaster Loksey: [QC1048,4 Into The Scarlet Monastery]', [
            ('Find the book "The Beginnings of the Undead Threat" on a shelf in the Library: [QC1160 Test of Lore]',
             '도서관 책장에서 "언데드 위협의 시작" 책을 찾으세요: [QC1160 Test of Lore]'),
        ]),
        # BalCon's Compendium hand-in at the 40-50 Thunder Bluff pass goes (before the new one is inserted below)
        ('[G34.4,46.9 Thunder Bluff]Turn in to Sage Truthseeker: [QT1049 Compendium of the Fallen] (the book from the Library)', None),
        ('== Scarlet Monastery (Graveyard) turn-ins == [F Tarren Mill]', [
            ('[G57.8,65.4 Undercity]Back in Undercity, in the Royal Quarter, turn in to Parqual Fintallas: [QT1160 Test of Lore]',
             '[G57.8,65.4 Undercity]언더시티로 돌아가 왕실 구역 파퀄 핀탈라스에게 퀘스트 완료: [QT1160 Test of Lore]'),
            ("! Orc, Troll, Tauren: Kalimdor now, at about 34 — the Compendium for Thunder Bluff and the Shimmering Flats' raceway quests (30-33, full XP only until about 35), then back here for Tarren Mill. (click to close)[O][A Orc, Troll, Tauren]",
             '※ 오크·트롤·타우렌: 34레벨 무렵 지금 칼림도어로 — 썬더 블러프에 타락의 개요 보고, 소금 평원 경주장 퀘스트(30~33레벨, 35 무렵까지만 경험치 온전), 그다음 타렌 밀로 돌아옵니다. (확인했으면 눌러 닫기)[O][A Orc, Troll, Tauren]'),
            ('[G61.9,59.1 Tirisfal Glades]Take the zeppelin to Orgrimmar from the zeppelin tower east of Undercity.[OC][A Orc, Troll, Tauren]',
             '[G61.9,59.1 Tirisfal Glades]언더시티 동쪽 비행선 탑에서 오그리마행 비행선을 타세요.[OC][A Orc, Troll, Tauren]'),
            ('[G45.2,63.8 Orgrimmar][F Thunder Bluff]Fly to Thunder Bluff.[OC][A Orc, Troll, Tauren]',
             '[G45.2,63.8 Orgrimmar][F 썬더 블러프]로 비행하세요.[OC][A Orc, Troll, Tauren]'),
            ('[G34.4,46.9 Thunder Bluff]Turn in to Sage Truthseeker: [QT1049 Compendium of the Fallen] (the book from the Library)[A Orc, Troll, Tauren]',
             '[G34.4,46.9 Thunder Bluff]현자 트루시커에게 퀘스트 완료: [QT1049 Compendium of the Fallen] (도서관에서 찾은 책)[A Orc, Troll, Tauren]'),
            ('[G46.8,50 Thunder Bluff][F Freewind Post]Fly to Freewind Post.[OC][A Orc, Troll, Tauren]',
             '[G46.8,50 Thunder Bluff][F 높새바람 봉우리]로 비행하세요.[OC][A Orc, Troll, Tauren]'),
            ('[G77.8,77.3 Thousand Needles]Down the lift and east along the canyon to the Mirage Raceway; accept from Kravel Koalbeard: [QA1110 Rocket Car Parts][A Orc, Troll, Tauren]',
             '[G77.8,77.3 Thousand Needles]승강기로 내려가 협곡을 따라 동쪽 신기루 경주장으로, 크라벨 코얼비어드에게 퀘스트 수락: [QA1110 Rocket Car Parts][A Orc, Troll, Tauren]'),
            ("[G77.8,77.3 Thousand Needles]Accept from Kravel Koalbeard: [QA5762 Hemet Nesingwary] (his crate for Nesingwary's camp in Stranglethorn, on the route)[A Orc, Troll, Tauren]",
             '[G77.8,77.3 Thousand Needles]크라벨 코얼비어드에게 퀘스트 수락: [QA5762 Hemet Nesingwary] (가시덤불 골짜기 네싱워리 야영지로 가져갈 상자, 경로에 있음)[A Orc, Troll, Tauren]'),
            ('[G78.1,77.1 Thousand Needles]Accept from Fizzle Brassbolts: [QA1104 Salt Flat Venom][A Orc, Troll, Tauren]',
             '[G78.1,77.1 Thousand Needles]피즐 브래스볼트에게 퀘스트 수락: [QA1104 Salt Flat Venom][A Orc, Troll, Tauren]'),
            ('[G78.1,77.1 Thousand Needles]Accept from Wizzle Brassbolts: [QA1105 Hardened Shells][A Orc, Troll, Tauren]',
             '[G78.1,77.1 Thousand Needles]위즐 브래스볼트에게 퀘스트 수락: [QA1105 Hardened Shells][A Orc, Troll, Tauren]'),
            ('[G80.2,75.9 Thousand Needles]Accept from Pozzik: [QA1176 Load Lightening][A Orc, Troll, Tauren]',
             '[G80.2,75.9 Thousand Needles]포지크에게 퀘스트 수락: [QA1176 Load Lightening][A Orc, Troll, Tauren]'),
            ('[G81.6,78.0 Thousand Needles]Accept from Trackmaster Zherin: [QA1175 A Bump in the Road][A Orc, Troll, Tauren]',
             '[G81.6,78.0 Thousand Needles]경주로 관리인 제린에게 퀘스트 수락: [QA1175 A Bump in the Road][A Orc, Troll, Tauren]'),
            ('[G75.7,57.3 Thousand Needles]North-west on the flats: kill the Saltstone Basilisks: [QC1175,1 A Bump in the Road][A Orc, Troll, Tauren]',
             '[G75.7,57.3 Thousand Needles]평원 북서쪽: 소금바위 바실리스크를 처치하세요: [QC1175,1 A Bump in the Road][A Orc, Troll, Tauren]'),
            ('[G74.7,56.4 Thousand Needles]On the western flats: shells from the Sparkleshell Tortoises: [QC1105 Hardened Shells][A Orc, Troll, Tauren]',
             '[G74.7,56.4 Thousand Needles]서쪽 평원: 반짝껍질 거북에게서 단단한 등껍질: [QC1105 Hardened Shells][A Orc, Troll, Tauren]'),
            ('[G74.7,56.4 Thousand Needles]Venom from the Scorpid Reavers of the north half (leave the Scorpid Terrors further south): [QC1104 Salt Flat Venom][A Orc, Troll, Tauren]',
             '[G74.7,56.4 Thousand Needles]북쪽 절반의 전갈 약탈자에게서 독 (남쪽의 전갈 공포는 피하세요): [QC1104 Salt Flat Venom][A Orc, Troll, Tauren]'),
            ('[G74.7,56.4 Thousand Needles]Rocket Car Rubble lies all over the northern flats: [QC1110 Rocket Car Parts][A Orc, Troll, Tauren]',
             '[G74.7,56.4 Thousand Needles]북쪽 평원 곳곳의 로켓 자동차 잔해: [QC1110 Rocket Car Parts][A Orc, Troll, Tauren]'),
            ('[G87.9,65.4 Thousand Needles]On the eastern flats: Hollow Vulture Bones from the vultures and scavengers: [QC1176 Load Lightening][A Orc, Troll, Tauren]',
             '[G87.9,65.4 Thousand Needles]동쪽 평원: 대머리수리와 청소부에게서 빈 대머리수리 뼈: [QC1176 Load Lightening][A Orc, Troll, Tauren]'),
            ('[G77.8,77.3 Thousand Needles]Back at the raceway, turn in to Kravel Koalbeard: [QT1110 Rocket Car Parts][A Orc, Troll, Tauren]',
             '[G77.8,77.3 Thousand Needles]경주장으로 돌아가 크라벨 코얼비어드에게 퀘스트 완료: [QT1110 Rocket Car Parts][A Orc, Troll, Tauren]'),
            ('[G78.1,77.1 Thousand Needles]Turn in to Fizzle Brassbolts: [QT1104 Salt Flat Venom][A Orc, Troll, Tauren]',
             '[G78.1,77.1 Thousand Needles]피즐 브래스볼트에게 퀘스트 완료: [QT1104 Salt Flat Venom][A Orc, Troll, Tauren]'),
            ('[G78.1,77.1 Thousand Needles]Turn in to Wizzle Brassbolts: [QT1105 Hardened Shells][A Orc, Troll, Tauren]',
             '[G78.1,77.1 Thousand Needles]위즐 브래스볼트에게 퀘스트 완료: [QT1105 Hardened Shells][A Orc, Troll, Tauren]'),
            ('[G80.2,75.9 Thousand Needles]Turn in to Pozzik: [QT1176 Load Lightening][A Orc, Troll, Tauren]',
             '[G80.2,75.9 Thousand Needles]포지크에게 퀘스트 완료: [QT1176 Load Lightening][A Orc, Troll, Tauren]'),
            ('[G78.4,87.9 Thousand Needles]South of the raceway: kill the Saltstone Crystalhides and Gazers (careful: the Gazers are 34-35): [QC1175 A Bump in the Road][A Orc, Troll, Tauren]',
             '[G78.4,87.9 Thousand Needles]경주장 남쪽: 소금바위 수정가죽과 응시자를 처치하세요 (응시자는 34~35, 하나씩): [QC1175 A Bump in the Road][A Orc, Troll, Tauren]'),
            ('[G81.6,78.0 Thousand Needles]Turn in to Trackmaster Zherin: [QT1175 A Bump in the Road][A Orc, Troll, Tauren]',
             '[G81.6,78.0 Thousand Needles]경주로 관리인 제린에게 퀘스트 완료: [QT1175 A Bump in the Road][A Orc, Troll, Tauren]'),
            ('[G51.6,26.0 Tanaris]South over the Tanaris border to Gadgetzan: [P Gadgetzan] (the flight path for 40-50)[A Orc, Troll, Tauren]',
             '[G51.6,26.0 Tanaris]남쪽 타나리스 경계를 넘어 가젯잔: [P 가젯잔] 비행 지점 (40-50에서 씀)[A Orc, Troll, Tauren]'),
            ('[G51.0,29.3 Tanaris][F Orgrimmar]Fly to Orgrimmar.[OC][A Orc, Troll, Tauren]',
             '[G51.0,29.3 Tanaris][F 오그리마]로 비행하세요.[OC][A Orc, Troll, Tauren]'),
            ("[G50.8,13.6 Durotar]Take the zeppelin to Undercity from the tower outside Orgrimmar's north gate.[OC][A Orc, Troll, Tauren]",
             '[G50.8,13.6 Durotar]오그리마 북문 밖 비행선 탑에서 언더시티행 비행선을 타세요.[OC][A Orc, Troll, Tauren]'),
        ]),
        ('[G35.7,10.8 Stranglethorn Vale]Turn in to Hemet Nesingwary: [QT583 Welcome to the Jungle]', [
            ("[G35.7,10.8 Stranglethorn Vale]If you have Kravel's crate, turn in to Hemet Nesingwary: [QT5762 Hemet Nesingwary][O]",
             '[G35.7,10.8 Stranglethorn Vale]크라벨의 상자가 있으면 헤메트 네싱워리에게 퀘스트 완료: [QT5762 Hemet Nesingwary][O]'),
        ]),
        # Forever's Carved Centaur Totems (Gurda Wildmane, Ghost Walker Post; level 40, 2,350 XP): the totems drop from
        # the Kolkar around Khan Dez'hepah, so it is taken and handed in with the Khan.
        ("[G55.4,55.8 Desolace]Accept [QA5386", [
            ('[G56.3,59.7 Desolace]Accept from Gurda Wildmane: [QA93225 Carved Centaur Totems] (new in Forever)',
             '[G56.3,59.7 Desolace]구르다 와일드메인에게 퀘스트 수락: [QA93225 Carved Centaur Totems] (포에버 신규)'),
        ]),
        ('Kill the Khan: [QC1365', [
            ('[G72,46 Desolace]Kill Kolkar centaurs around the Khan for the totems: [QC93225 Carved Centaur Totems]',
             '[G72,46 Desolace]칸 주변의 콜카르 켄타우로스를 잡아 조각한 켄타우로스 토템을 모으세요: [QC93225 Carved Centaur Totems]'),
        ]),
        ('[G55.4,55.8 Desolace]Turn in [QT5386', [
            ('[G56.3,59.7 Desolace]Turn in to Gurda Wildmane: [QT93225 Carved Centaur Totems]',
             '[G56.3,59.7 Desolace]구르다 와일드메인에게 퀘스트 완료: [QT93225 Carved Centaur Totems]'),
        ]),
        # Forever's Silky Sutures (Doctor Gregory Victor, Hammerfall; level 36, in Polestar's Arathi guide): Surgical
        # Spidersilk from the plains creepers on the way to and from the trolls. Its follow-up, Ward Restocking, sends you
        # back to 60.2,58.9 alone, so it is left out.
        ('[G67,63.4 Arathi Highlands]Kill trolls to complete: [QC677', [
            ('[G73.4,36.9 Arathi Highlands]Accept from Doctor Gregory Victor: [QA97539 Silky Sutures] (new in Forever)',
             '[G73.4,36.9 Arathi Highlands]의사 그레고리 빅터에게 퀘스트 수락: [QA97539 Silky Sutures] (포에버 신규)'),
            ('[G66.4,50.8 Arathi Highlands]On the way south, kill Plains Creepers for the Surgical Spidersilk: [QC97539 Silky Sutures]',
             '[G66.4,50.8 Arathi Highlands]남쪽으로 가며 평원타란툴라를 잡아 외과용 거미줄을 모으세요: [QC97539 Silky Sutures]'),
        ]),
        ('[G74.2,33.9 Arathi Highlands]Turn in to Drum Fel: [QT677', [
            ('[G73.4,36.9 Arathi Highlands]Turn in to Doctor Gregory Victor: [QT97539 Silky Sutures]',
             '[G73.4,36.9 Arathi Highlands]의사 그레고리 빅터에게 퀘스트 완료: [QT97539 Silky Sutures]'),
        ]),
        # Thousand Needles before Razorfen Kraul (12-03): Hillsbrad ends at about 29, Freewind Post brings you to 30-31
        # for the Kraul, and the Great Lift is next to it: Thunder Bluff -> Camp Taurajo -> Thousand Needles -> Ratchet
        # (Blueleaf Tubers) -> Razorfen Kraul -> Thunder Bluff turn-ins (Steelsnap too)
        ('[G46.8,50 Thunder Bluff][F Ratchet]Fly to Ratchet.[OC]', [
            ('[G61.5,80.9 Thunder Bluff]On the Hunter Rise, accept from Melor Stonehoof: [QA1131 Steelsnap]',
             '[G61.5,80.9 Thunder Bluff]사냥꾼의 봉우리 멜로르 스톤후프에게 퀘스트 수락: [QA1131 무쇠이빨]'),
            # Skywatcher Plateau (Forever new, the Earthen Ring, quests 29-30, user 12-04: "ends right at 30"): north of
            # Thunder Bluff, down a lift; Polestar's Ashenvale guide does them the same way (07-ashenvale)
            ('! Skywatcher Plateau first, north of Thunder Bluff: the Earthen Ring camp has three level 29-30 quests (Forever new) that bring you to 30. Take a lift down and go round to the plateau\'s north end. (click to close)[O]',
             '※ 먼저 썬더 블러프 북쪽 하늘감시자 고원: 대지 고리회 야영지의 29~30레벨 퀘스트 3개(포에버 신규)로 30레벨을 채웁니다. 승강기로 내려가 고원 북쪽 끝으로 돌아 올라가세요. (확인했으면 눌러 닫기)[O]'),
            ('[G32.5,20.0 Mulgore]At the Earthen Ring camp, accept from Yorn Grimtotem: [QA96260 Stronger than Steel]',
             '[G32.5,20.0 Mulgore]대지 고리회 야영지 Yorn Grimtotem에게 퀘스트 수락: [QA96260 Stronger than Steel]'),
            ("[G32.5,20.7 Mulgore]Accept from Mazu'kon: [QA96241 Talkin' bout Toxins, Mon]",
             "[G32.5,20.7 Mulgore]Mazu'kon에게 퀘스트 수락: [QA96241 Talkin' bout Toxins, Mon]"),
            ('[G33.4,22.6 Mulgore]Accept from Muln Earthfury: [QA96259 Defending the Dead]',
             '[G33.4,22.6 Mulgore]멀른 어스퓨리에게 퀘스트 수락: [QA96259 Defending the Dead]'),
            ('[G31.8,10.8 Mulgore]North at Gloomrise: kill the Gloomrise Hatchlings and Soldiers: [QC96259 Defending the Dead]',
             '[G31.8,10.8 Mulgore]북쪽 Gloomrise: Gloomrise Hatchling과 Gloomrise Soldier를 처치하세요: [QC96259 Defending the Dead]'),
            ('[G31.4,11.4 Mulgore]Collect Crystalline Silk from the Gloomrise Spinners: [QC96260 Stronger than Steel]',
             '[G31.4,11.4 Mulgore]Gloomrise Spinner에게서 Crystalline Silk: [QC96260 Stronger than Steel]'),
            ("[G32.4,9.6 Mulgore]Use the Toxin Extractor on the Gnawed Corpses for the toxin samples: [QC96241 Talkin' bout Toxins, Mon]",
             "[G32.4,9.6 Mulgore]Gnawed Corpse에 Toxin Extractor를 사용해 Gloomrise Toxin Sample: [QC96241 Talkin' bout Toxins, Mon]"),
            ('[G32.5,20.0 Mulgore]Back at the camp, turn in to Yorn Grimtotem: [QT96260 Stronger than Steel]',
             '[G32.5,20.0 Mulgore]야영지로 돌아가 Yorn Grimtotem에게 퀘스트 완료: [QT96260 Stronger than Steel]'),
            ("[G32.5,20.7 Mulgore]Turn in to Mazu'kon: [QT96241 Talkin' bout Toxins, Mon]",
             "[G32.5,20.7 Mulgore]Mazu'kon에게 퀘스트 완료: [QT96241 Talkin' bout Toxins, Mon]"),
            ('[G33.4,22.6 Mulgore]Turn in to Muln Earthfury: [QT96259 Defending the Dead]',
             '[G33.4,22.6 Mulgore]멀른 어스퓨리에게 퀘스트 완료: [QT96259 Defending the Dead]'),
            ('[G33.4,22.6 Mulgore]With a group: then accept [QA96261 The Broodmother][O]',
             '[G33.4,22.6 Mulgore]파티가 있으면: 이어서 퀘스트 수락 [QA96261 The Broodmother][O]'),
            ('[G33.7,6.8 Mulgore]Broodmother Valraxx (30, elite) at the north end of Gloomrise: [QC96261 The Broodmother][O]',
             '[G33.7,6.8 Mulgore]Gloomrise 북쪽 끝 Broodmother Valraxx(30, 정예): [QC96261 The Broodmother][O]'),
            ('If she drops the Bloody Parchment, accept [QA96294 A Darker Truth][O]',
             'Bloody Parchment가 나오면 퀘스트 수락: [QA96294 A Darker Truth][O]'),
            ('[G33.4,22.6 Mulgore]Turn in to Muln Earthfury: [QT96261 The Broodmother][O]',
             '[G33.4,22.6 Mulgore]멀른 어스퓨리에게 퀘스트 완료: [QT96261 The Broodmother][O]'),
            ('[G33.4,22.6 Mulgore]Turn in [QT96294 A Darker Truth][O]',
             '[G33.4,22.6 Mulgore]퀘스트 완료: [QT96294 A Darker Truth][O]'),
            ('[G46.8,50 Thunder Bluff]Back up a lift into Thunder Bluff to the wind rider master.[OC]',
             '[G46.8,50 Thunder Bluff]승강기로 썬더 블러프에 올라가 비행 조련사에게 가세요.[OC]'),
            ("! Thousand Needles first: Freewind Post once, with the Tests of Faith, Endurance and Strength (the Scarlet Monastery's Test of Lore chain), takes you to 30-31 for Razorfen Kraul next to the Great Lift. (click to close)[O]",
             '※ 버섯구름 봉우리를 먼저 합니다: 높새바람 봉우리 한 번에 믿음·인내·힘의 시험까지 (붉은십자군 수도원 지식의 시험 연계) 하면 30~31레벨이 되고, 가시덩굴 우리는 거대 승강기 바로 옆입니다. (확인했으면 눌러 닫기)[O]'),
            ('[G46.8,50 Thunder Bluff][F Camp Taurajo]Fly to Camp Taurajo.[OC]',
             '[G46.8,50 Thunder Bluff][F 타우라조 야영지]로 비행하세요.[OC]'),
            ('[G32,22 Thousand Needles]Go to the Great Lift at this point.[OC]',
             '[G32,22 Thousand Needles]지점에 있는 구름 승강장으로 이동하세요.[OC]'),
            ('[G21.4,32.6 Thousand Needles]Down the Great Lift, head west to Wizlo Bearingshiner and accept [QA5151 Hypercapacitor Gizmo]',
             '[G21.4,32.6 Thousand Needles]거대 승강기로 내려와 서쪽 위즐로 베어링샤이너에게 퀘스트 수락: [QA5151 초전도 장치]'),
            ('[G22.8,24.6 Thousand Needles]Open the cage, kill the Enraged Panther and take the gizmo: [QC5151 Hypercapacitor Gizmo]',
             '[G22.8,24.6 Thousand Needles]우리를 열고 성난 표범을 처치해 장치를 회수하세요: [QC5151 초전도 장치]'),
            ('[G17.8,19.8 Thousand Needles]Kill Steelsnap, the hyena roaming here: [QC1131 Steelsnap]',
             '[G17.8,19.8 Thousand Needles]이 근처를 돌아다니는 하이에나 무쇠이빨을 처치하세요: [QC1131 무쇠이빨]'),
            ('[G21.4,32.6 Thousand Needles]Turn in to Wizlo: [QT5151 Hypercapacitor Gizmo]',
             '[G21.4,32.6 Thousand Needles]위즐로에게 퀘스트 완료: [QT5151 초전도 장치]'),
            ('[G45.6,50.6 Thousand Needles]Go to Freewind Post at this point.[OC]',
             '[G45.6,50.6 Thousand Needles]지점에 있는 높새바람 봉우리로 이동하세요.[OC]'),
            ('Discover the [P Freewind Post] flight path.[OC]',
             '새로운 비행 지점을 발견하세요. [P 높새바람 봉우리][OC]'),
            ('[G46.2,51.5 Thousand Needles]Accept from Jandia: [QA98069 Stolen Freewind Supplies] (new in Forever)',
             '[G46.2,51.5 Thousand Needles]잔디아에게 퀘스트 수락: [QA98069 도둑맞은 높새바람 보급품] (포에버 신규)'),
            ('[G46.2,51.5 Thousand Needles]Accept from Jandia: [QA98070 Stop the Screeching] (new in Forever)',
             '[G46.2,51.5 Thousand Needles]잔디아에게 퀘스트 수락: [QA98070 비명소리를 멈춰라] (포에버 신규)'),
            ('[G53.9,41.5 Thousand Needles]Accept from Dorn Plainstalker: [QA1149 Test of Faith]',
             '[G53.9,41.5 Thousand Needles]도른 플레인스토커에게 퀘스트 수락: [QA1149 믿음의 시험]'),
            ("After you're teleported, jump off. Turn in [QT1149 Test of Faith]",
             '순간이동한 뒤에 뛰어내리세요. 퀘스트 완료: [QT1149 믿음의 시험]'),
            ('[G53.9,41.5 Thousand Needles]Accept from Dorn Plainstalker: [QA1150 Test of Endurance] — Scarlet Monastery chain (Test of Lore)',
             '[G53.9,41.5 Thousand Needles]도른 플레인스토커에게 퀘스트 수락: [QA1150 인내의 시험] — ◆붉은십자군 수도원 연계(지식의 시험)'),
            ('Also check these spots for eggs. ([L 52.4,55.2][L 37.7,56.2])[OC]',
             '알은 다음 위치도 확인하세요. ([L 52.4,55.2][L 37.7,56.2])[OC]'),
            ('[G26.8,54.5 Thousand Needles]On the way west to Roguefeather Den, kill 5 each of Screeching Harpies, Roguefeathers and Windcallers: [QC98070 Stop the Screeching]',
             '[G26.8,54.5 Thousand Needles]서쪽 마루둥지로 가는 길의 비명 하피(하피·도적깃털·바람술사) 5마리씩 처치: [QC98070 비명소리를 멈춰라]'),
            ('Collect 8 Stolen Freewind Supplies in the same area: [QC98069 Stolen Freewind Supplies]',
             '같은 곳에서 도둑맞은 보급품 8개를 모으세요: [QC98069 도둑맞은 높새바람 보급품]'),
            ("[G26.5,55.5 Thousand Needles]In the same harpy camp, summon and kill Grenka Bloodscreech for Grenka's Claw: [QC1150 Test of Endurance]",
             '[G26.5,55.5 Thousand Needles]같은 하피 야영지에서 그렌카 블러드스크리치를 불러내 처치하고 그렌카의 발톱을 얻으세요: [QC1150 인내의 시험]'),
            ('[G12,32 Thousand Needles]Go to the Roguefeather Den at this point.[OC]',
             '[G12,32 Thousand Needles]지점의 마루둥지로 이동하세요.[OC]'),
            ('Pick up eggs while killing wind serpents. [G17.8,40.6 Thousand Needles]Accept [QA4770 Homeward Bound]',
             '알을 주우면서 와이번들을 사냥하세요. [G17.8,40.6 Thousand Needles]퀘스트 수락: [QA4770 집으로]'),
            ('A simple escort quest. Escort to finish: [QC4770 Homeward Bound]',
             '단순한 호위 퀘스트입니다. 호위하여 완수하세요: [QC4770 집으로]'),
            ('[G21.6,32.2 Thousand Needles]Turn in [QT4770 Homeward Bound]',
             '[G21.6,32.2 Thousand Needles]퀘스트 완료: [QT4770 집으로]'),
            ('[G46.2,51.5 Thousand Needles]Back at Freewind Post, turn in to Jandia: [QT98069 Stolen Freewind Supplies]',
             '[G46.2,51.5 Thousand Needles]높새바람 봉우리로 돌아와 잔디아에게 퀘스트 완료: [QT98069 도둑맞은 높새바람 보급품]'),
            ('[G46.2,51.5 Thousand Needles]Turn in to Jandia: [QT98070 Stop the Screeching]',
             '[G46.2,51.5 Thousand Needles]잔디아에게 퀘스트 완료: [QT98070 비명소리를 멈춰라]'),
            ('[G53.9,41.5 Thousand Needles]Turn in to Dorn Plainstalker: [QT1150 Test of Endurance]',
             '[G53.9,41.5 Thousand Needles]도른 플레인스토커에게 퀘스트 완료: [QT1150 인내의 시험]'),
            ('[G53.9,41.5 Thousand Needles]Then accept [QA1151 Test of Strength] — Scarlet Monastery chain (Test of Lore)',
             '[G53.9,41.5 Thousand Needles]이어서 퀘스트 수락: [QA1151 힘의 시험] — ◆붉은십자군 수도원 연계(지식의 시험)'),
            ("[G17.1,38.1 Thousand Needles]Find Rok'Alim the Pounder (a rock elemental wandering west of Freewind, also seen near 10.6,23.1) and take his Fragments: [QC1151 Test of Strength]",
             '[G17.1,38.1 Thousand Needles]높새바람 서쪽을 돌아다니는 바위 정령 강타자 록알림을 찾아(10.6,23.1 근처에도 나타남) 록알림의 조각을 얻으세요: [QC1151 힘의 시험]'),
            ('[G53.9,41.5 Thousand Needles]Back to Dorn Plainstalker: [QT1151 Test of Strength]',
             '[G53.9,41.5 Thousand Needles]도른 플레인스토커에게 퀘스트 완료: [QT1151 힘의 시험]'),
            ('[G53.9,41.5 Thousand Needles]Then accept [QA1152 Test of Lore] (taken to Parqual Fintallas in Undercity — the Scarlet Monastery tab goes on from there)',
             '[G53.9,41.5 Thousand Needles]이어서 퀘스트 수락: [QA1152 지식의 시험] (언더시티 파쿠알 핀탈라스에게 — 이후는 붉은십자군 수도원 탭이 이어 갑니다)'),
            ('[G45.6,50.6 Thousand Needles][F Ratchet]Fly to Ratchet from Freewind Post (for Razorfen Kraul).[OC]',
             '[G45.6,50.6 Thousand Needles][F 톱니항]높새바람 봉우리에서 톱니항으로 비행하세요 (가시덩굴 우리 준비).[OC]'),
        ]),
        ('[G46.8,50 Thunder Bluff][F Ratchet]Fly to Ratchet.[OC]', None),
        ('[G34.4,46.9 Thunder Bluff]Accept from Sage Truthseeker', [
            ('[G61.5,80.9 Thunder Bluff]On the Hunter Rise, turn in to Melor Stonehoof: [QT1131 Steelsnap]',
             '[G61.5,80.9 Thunder Bluff]사냥꾼의 봉우리 멜로르 스톤후프에게 퀘스트 완료: [QT1131 무쇠이빨]'),
        ]),
        # Dalaran on the Hillsbrad visit after the Scarlet Monastery (about 33.5): Source of Power in the Apothecarium,
        # the Tarren Mill quests with the others, the key and the bloodstones with the Alterac stop, then the patrols
        # (Blood in the Streets needs them handed in, game data), the way along the lake and the run
        ('[G56.2,92.2 Undercity]In the Royal Quarter, accept from Varimathras (or get it shared): [QA1048', [
            ('[G46.6,74.4 Undercity]Accept from Doctor Martin Felben in the Apothecarium (or get it shared): [QA96988 Source of Power] — Dungeon prereq (Dalaran)',
             '[G46.6,74.4 Undercity]연금술 실험실 박사 마틴 펠벤에게 퀘스트 수락 (또는 파티원에게 공유받기): [QA96988 Source of Power] — ◆던전 선행(달라란)'),
        ]),
        ('[S Tarren Mill]Set your Hearthstone to Tarren Mill.', [
            ('* Dalaran — Lv33.5 -> about Lv34.5 · recommended Lv33 (quests require level 30; done on this Hillsbrad visit)',
             '★ 달라란 — Lv33.5 → 약 Lv34.5 · 권장 Lv33 (퀘스트 요구 레벨 30, 이번 힐스브래드 방문에 함께)'),
            ('[G62.6,20.6 Hillsbrad Foothills]Accept from Melisara in Tarren Mill (or get it shared): [QA96986 The Grave Knight]',
             '[G62.6,20.6 Hillsbrad Foothills]타렌 밀농장 멜리사라에게 퀘스트 수락 (또는 파티원에게 공유받기): [QA96986 무덤 기사]'),
            ('[G61.6,20.8 Hillsbrad Foothills]Accept from Magus Wordeen Voidglare (or get it shared): [QA93680 Key to the City] — Dungeon prereq (Dalaran)',
             '[G61.6,20.8 Hillsbrad Foothills]학자 워딘 보이드글레어에게 퀘스트 수락 (또는 파티원에게 공유받기): [QA93680 Key to the City] — ◆던전 선행(달라란)'),
            ('[G61.6,20.8 Hillsbrad Foothills]Accept (or get it shared): [QA544 Prison Break In] — Dungeon prereq (Dalaran)',
             '[G61.6,20.8 Hillsbrad Foothills]퀘스트 수락 (또는 파티원에게 공유받기): [QA544 감옥 습격] — ◆던전 선행(달라란)'),
        ]),
        ('[G21,80 Alterac Mountains]Kill the Dalaran mobs outside Dalaran', [
            ('[G16.4,89.3 Alterac Mountains]Loot the Grimy Key from the Jailor\'s Locker in southwestern Alterac Mountains (toward Lordamere Lake): [QC93680 Key to the City]',
             '[G16.4,89.3 Alterac Mountains]알터랙 산맥 남서쪽(로더미어 호수 쪽) 교도관의 사물함에서 때 묻은 열쇠: [QC93680 Key to the City]'),
            ('[G21,84 Alterac Mountains]Just north, at the Dalaran internment camp: loot 4 Bloodstones from the 4 undead traitors (Ricter, Alina, Dermot, Kegan): [QC544 Prison Break In]',
             '[G21,84 Alterac Mountains]바로 북쪽 달라란 수용소: 언데드 배반자 4명(릭터·알리나·더모트·케건)에게서 혈석 4개: [QC544 감옥 습격]'),
        ]),
        ('[G52,53 Hillsbrad Foothills]Go to this spot.', [
            ('[G61.6,20.8 Hillsbrad Foothills]Turn in to Magus Wordeen Voidglare: [QT93680 Key to the City] — Dungeon prereq (Dalaran)',
             '[G61.6,20.8 Hillsbrad Foothills]학자 워딘 보이드글레어에게 퀘스트 완료: [QT93680 Key to the City] — ◆던전 선행(달라란)'),
            ('[G61.6,20.8 Hillsbrad Foothills]Turn in [QT544 Prison Break In] — Dungeon prereq (Dalaran)',
             '[G61.6,20.8 Hillsbrad Foothills]퀘스트 완료: [QT544 감옥 습격] — ◆던전 선행(달라란)'),
            ('[G61.6,20.8 Hillsbrad Foothills]Then accept (or get it shared): [QA545 Dalaran Patrols] — Dungeon chain (Dalaran)',
             '[G61.6,20.8 Hillsbrad Foothills]이어서 퀘스트 수락 (또는 파티원에게 공유받기): [QA545 달라란 순찰] — ◆던전 연계(달라란)'),
            ('[G22.4,56.6 Alterac Mountains]Go to the east side of Dalaran\'s walls and kill 6 Dalaran Summoners and 8 Enslaved Earth Elementals: [QC545 Dalaran Patrols]',
             '[G22.4,56.6 Alterac Mountains]달라란 성벽 동쪽으로 가서 달라란 소환사 6명과 노예 바위 정령 8마리를 처치하세요: [QC545 달라란 순찰]'),
            ('[G61.6,20.8 Hillsbrad Foothills]Back in Tarren Mill, turn in [QT545 Dalaran Patrols] — Dungeon chain (Dalaran)',
             '[G61.6,20.8 Hillsbrad Foothills]타렌 밀로 돌아가 퀘스트 완료: [QT545 달라란 순찰] — ◆던전 연계(달라란)'),
            ('[G61.6,20.8 Hillsbrad Foothills]Then accept [QA92434 Blood in the Streets] — Dungeon prereq (Dalaran)',
             '[G61.6,20.8 Hillsbrad Foothills]이어서 퀘스트 수락: [QA92434 Blood in the Streets] — ◆던전 선행(달라란)'),
            ('Find the way into Dalaran along Lordamere Lake: [QC92434 Blood in the Streets]',
             '로더미어 호수를 따라 달라란으로 들어가는 길을 찾으세요: [QC92434 Blood in the Streets]'),
            ('[G68.4,45.2 Silverpine Forest]Turn in to the image of Archmage Modera: [QT92434 Blood in the Streets] — Dungeon prereq (Dalaran)',
             '[G68.4,45.2 Silverpine Forest]대마법사 모데라의 환영에게 퀘스트 완료: [QT92434 Blood in the Streets] — ◆던전 선행(달라란)'),
            ('[G68.4,45.2 Silverpine Forest]Then accept (or get it shared): [QA96984 Heart of Disruption]',
             '[G68.4,45.2 Silverpine Forest]이어서 퀘스트 수락 (또는 파티원에게 공유받기): [QA96984 Heart of Disruption]'),
            ('Enter the Dalaran dungeon and collect 6 Cracked Warden Cores from the Broken Wardens: [QC96988 Source of Power]',
             '달라란 던전 입구로 들어가세요 부서진 파수꾼에게서 금 간 파수꾼 핵 6개: [QC96988 Source of Power]'),
            ('Kill the Grave Knight Atrexis: [QC96986 The Grave Knight]', '무덤 기사 아트렉시스를 처치하세요: [QC96986 무덤 기사]'),
            ('Collect the arcane motes inside Dalaran: [QC96984 Heart of Disruption]', '달라란 안의 비전 티끌을 모으세요: [QC96984 Heart of Disruption]'),
            ('If Lexi Copperclutch near the entrance offers it, accept [QA96987 Opportunistic Education][OC]',
             '입구 근처 렉시 코퍼클러치에게 받을 수 있다면 퀘스트 수락: [QA96987 Opportunistic Education][OC]'),
            ('The book "The Founding of Dalaran": [QC96987 Opportunistic Education][OC]', '"달라란의 창건" 책: [QC96987 Opportunistic Education][OC]'),
            ('Turn in to Lexi Copperclutch: [QT96987 Opportunistic Education][O]', '렉시 코퍼클러치에게 퀘스트 완료: [QT96987 Opportunistic Education][O]'),
            ('[G62.6,20.6 Hillsbrad Foothills]Leave the dungeon and go back to Tarren Mill; turn in to Melisara: [QT96986 The Grave Knight]',
             '[G62.6,20.6 Hillsbrad Foothills]던전을 나와 타렌 밀농장으로 돌아가 멜리사라에게 퀘스트 완료: [QT96986 무덤 기사]'),
            ('[G61.6,20.8 Hillsbrad Foothills]Turn in to Magus Wordeen Voidglare: [QT96984 Heart of Disruption]',
             '[G61.6,20.8 Hillsbrad Foothills]학자 워딘 보이드글레어에게 퀘스트 완료: [QT96984 Heart of Disruption]'),
        ]),
        ('[G61.9,59.1 Tirisfal Glades]Take the zeppelin to Stranglethorn Vale', [
            ('[G46.6,74.4 Undercity]In the Apothecarium, turn in to Doctor Martin Felben: [QT96988 Source of Power]',
             '[G46.6,74.4 Undercity]연금술 실험실 박사 마틴 펠벤에게 퀘스트 완료: [QT96988 Source of Power]'),
        ]),
        ('enter the Library wing (keep collecting', [
            ('[G56.2,92.2 Undercity]Level 33 now and no "Into The Scarlet Monastery" yet? Accept it from Varimathras in the Royal Quarter before the Library (its Houndmaster Loksey objective is only there): [QA1048 Into The Scarlet Monastery]',
             '[G56.2,92.2 Undercity]33레벨이 됐는데 "붉은십자군 수도원으로"가 없다면 도서관 전에 왕실 지구 바리마트라스에게 받으세요 (사냥개조련사 록시는 도서관에만 있습니다): [QA1048 붉은십자군 수도원으로]'),
        ]),
        # The Drowned City chain (game data): The Vile Reef -> The Gurubashi Legends of Old (a book at the Ruins of
        # Zul'Kunda) -> Locating the Lost City (the cave) -> the quests inside, which also want Enemies in the Water.
        # It is all done on the second Stranglethorn visit (the log is full on the first): the book with the
        # Zul'Kunda trolls, the cave and the skirmishers right before the run, handed in at Grom'gol before going in.
        ('[QA95770 Locating', None), ('[QA95773 Enemies', None), ('[QC95770 Locating', None),
        ('[QC95773 Enemies', None), ('[QT95770 Locating', None), ('[QT95773 Enemies', None),
        ('If offered, accept next: [QA95775', None), ('If offered, accept next: [QA95776', None),
        # Trollbane is only handed in at Hammerfall in the 40-50 guide: taken on the second visit, it keeps the log
        # under 20 through Desolace
        ('[QA638 Trollbane]', None),
        ('[G39.8,36.8 Stranglethorn Vale]Kill Shadowmaw Panthers', [
            ('[G32.2,27.7 Stranglethorn Vale]Accept from Nimboya: [QA638 Trollbane] (deliver to Hammerfall in Arathi — later)',
             '[G32.2,27.7 Stranglethorn Vale]님보야에게 퀘스트 수락: [QA638 트롤베인] (아라시 고원 해머폴에 전달 — 나중에)'),
            ("[G32.3,27.7 Stranglethorn Vale]Next to him, accept from Kin'weelay: [QA95748 The Gurubashi Legends of Old] — Dungeon prereq (Drowned City)",
             '[G32.3,27.7 Stranglethorn Vale]바로 옆 킨윌레이에게 퀘스트 수락: [QA95748 구루바시의 옛 전설] — ◆던전 선행(가라앉은 도시)'),
        ]),
        ("[G33.6,19.2 Stranglethorn Vale]Kill Sin'Dall", [
            ("[G23,12 Stranglethorn Vale]At the Ruins of Zul'Kunda, click the \"Fall of Gurubashi\" book: [QC95748 The Gurubashi Legends of Old]",
             '[G23,12 Stranglethorn Vale]줄쿤다 폐허에서 "구루바시의 몰락" 책을 클릭하세요: [QC95748 구루바시의 옛 전설]'),
        ]),
        ('* The Drowned City — about', [
            ("[G32.3,27.7 Stranglethorn Vale]Turn in to Kin'weelay: [QT95748 The Gurubashi Legends of Old]",
             '[G32.3,27.7 Stranglethorn Vale]킨윌레이에게 퀘스트 완료: [QT95748 구루바시의 옛 전설]'),
            ("[G32.3,27.7 Stranglethorn Vale]Then accept from Kin'weelay: [QA95770 Locating the Lost City] — Dungeon prereq (Drowned City)",
             '[G32.3,27.7 Stranglethorn Vale]이어서 킨윌레이에게 퀘스트 수락: [QA95770 잃어버린 도시 찾기] — ◆던전 선행(가라앉은 도시)'),
            ("[G32.2,28.9 Stranglethorn Vale]Accept from Commander Aggro'gosh: [QA95773 Enemies in the Water] — Dungeon prereq (Drowned City)",
             '[G32.2,28.9 Stranglethorn Vale]사령관 아그로고쉬에게 퀘스트 수락: [QA95773 물속의 적] — ◆던전 선행(가라앉은 도시)'),
            ('[G21.4,27.9 Stranglethorn Vale]Swim west past the Vile Reef and find the underwater cave: [QC95770 Locating the Lost City]',
             '[G21.4,27.9 Stranglethorn Vale]썩은내 산호초 서쪽으로 헤엄쳐 바닷속 동굴을 찾으세요: [QC95770 잃어버린 도시 찾기]'),
            ('[G23.1,30.6 Stranglethorn Vale]Kill Brinescale Skirmishers around the cave for 10 tridents: [QC95773 Enemies in the Water]',
             '[G23.1,30.6 Stranglethorn Vale]동굴 주변 브라인스케일 척후병을 잡아 삼지창 10개를 모으세요: [QC95773 물속의 적]'),
            ("[G32.3,27.7 Stranglethorn Vale]Swim back to Grom'gol and turn in to Kin'weelay (the quests inside need it): [QT95770 Locating the Lost City]",
             '[G32.3,27.7 Stranglethorn Vale]그롬골로 돌아가 킨윌레이에게 퀘스트 완료 (던전 안 퀘스트를 받으려면 필요합니다): [QT95770 잃어버린 도시 찾기]'),
            ("[G32.2,28.9 Stranglethorn Vale]Turn in to Commander Aggro'gosh: [QT95773 Enemies in the Water]",
             '[G32.2,28.9 Stranglethorn Vale]사령관 아그로고쉬에게 퀘스트 완료: [QT95773 물속의 적]'),
        ]),
        # Stranglethorn in one sweep (user 12-06: Booty Bay's and Grom'gol's quests overlap, e.g. the river crocolisk
        # skins and the young tigers): Booty Bay's quests are taken on the FIRST visit and worked with Nesingwary's hunts,
        # like Polestar's own route (forever/horde/30-40/03-stranglethorn-vale). The walk Grom'gol -> Booty Bay moves from
        # the second visit to the first (same distance), and Forever's Zimmix chain (97328/97329/97331, 2,750 XP each, by
        # the Bloodscalp ruins the route passes) goes with it. Deletions of the second visit's lines come first: the same
        # objectives are added to the first visit below.
        ('[G27,77 Stranglethorn Vale]Run south along the road to Booty Bay.', ('cut', "[F Grom'gol Base Camp]Fly to Grom'gol Base Camp.")),
        ('[QC605 Singing Blue Shards]', None), ('[QC189 Bloodscalp Ears]', None), ('[QC213 Hostile Takeover]', None),
        ('[QT605 Singing Blue Shards]', None), ('[QT189 Bloodscalp Ears]', None), ('[QT213 Hostile Takeover]', None),
        ('[QA600 Venture Company Mining]', ('sub', 'Then accept from Crank Fizzlebub', 'Accept from Crank Fizzlebub')),
        ('[QA209 Skullsplitter Tusks]', ('sub', 'Then accept from Kebok', 'Accept from Kebok')),
        ('[QA600 Venture Company Mining]', ('sub', '이어서 크랭크 피즐버브에게', '크랭크 피즐버브에게')),
        ('[QA209 Skullsplitter Tusks]', ('sub', '이어서 케복에게', '케복에게')),
        # second visit: the Snapjaw skins by the Shadowmaw panthers, handed in at Booty Bay with the others
        ("[G21.4,11.4 Stranglethorn Vale]Kill trolls to complete: [QC582", [
            ('[G39.9,28.4 Stranglethorn Vale]On the river just west of the panthers, kill Snapjaw Crocolisks for their skins: [QC577 Some Assembly Required]',
             '[G39.9,28.4 Stranglethorn Vale]퓨마 서쪽 강가의 무쇠턱 악어를 잡아 가죽을 모으세요: [QC577 무쇠턱 악어 가죽]'),
        ]),
        ('[QA600 Venture Company Mining]', [
            ('[G28.2,76.2 Stranglethorn Vale]Turn in to Drizzlik: [QT577 Some Assembly Required]',
             '[G28.2,76.2 Stranglethorn Vale]드리즐릭에게 퀘스트 완료: [QT577 무쇠턱 악어 가죽]'),
            ('[G26.8,73.6 Stranglethorn Vale]On the pier, accept from Wharfmaster Lozgil: [QA97332 Twice Misplaced Trust] (a package for Powderfuse Port in the Riverglades — new in Forever)[O]',
             '[G26.8,73.6 Stranglethorn Vale]부두의 부두관리인 로즈길에게 퀘스트 수락: [QA97332 두 번 어긋난 믿음] (강물터 화약도화선 항구로 가는 꾸러미 — 포에버 신규)[O]'),
        ]),
        # first visit: Grom'gol -> Booty Bay (flight path and its quests) -> fly back -> Nesingwary
        ("[G35.6,10.8 Stranglethorn Vale]Head north to Nesingwary's Expedition.", [
            ("[G27,77 Stranglethorn Vale]Run south along the coast road to Booty Bay: its quests are worked together with Nesingwary's hunts up north.[OC]",
             '[G27,77 Stranglethorn Vale]남쪽 해안 길을 따라 무법항까지 달려가세요: 무법항 퀘스트를 북쪽 네싱워리 사냥과 함께 합니다.[OC]'),
            ('[G26.8,77 Stranglethorn Vale]Discover the flight path: [P Booty Bay][OC]',
             '[G26.8,77 Stranglethorn Vale]새로운 비행 지점을 발견하세요: [P 무법항][OC]'),
            ('[G28.2,76.2 Stranglethorn Vale]Accept from Drizzlik: [QA575 Supply and Demand]',
             '[G28.2,76.2 Stranglethorn Vale]드리즐릭에게 퀘스트 수락: [QA575 민물 악어 가죽]'),
            ('[G27.1,77.2 Stranglethorn Vale]Accept from Crank Fizzlebub: [QA605 Singing Blue Shards]',
             '[G27.1,77.2 Stranglethorn Vale]크랭크 피즐버브에게 퀘스트 수락: [QA605 노래하는 수정 조각]'),
            ('[G27,77.1 Stranglethorn Vale]Accept from Kebok: [QA189 Bloodscalp Ears]',
             '[G27,77.1 Stranglethorn Vale]케복에게 퀘스트 수락: [QA189 붉은머리부족의 귀]'),
            ('[G27,77.1 Stranglethorn Vale]Accept from Kebok: [QA213 Hostile Takeover]',
             '[G27,77.1 Stranglethorn Vale]케복에게 퀘스트 수락: [QA213 적대적 탈취]'),
            ('[G27,77.1 Stranglethorn Vale]Accept from Krazek: [QA201 Investigate the Camp]',
             '[G27,77.1 Stranglethorn Vale]크라젝에게 퀘스트 수락: [QA201 야영지 조사]'),
            ("[F Grom'gol Base Camp]Fly back to Grom'gol Base Camp.[OC]",
             '[F 그롬골 주둔지]로 다시 비행하세요.[OC]'),
        ]),
        ('[G33.8,13.2 Stranglethorn Vale]Kill Young Stranglethorn Tigers', [
            ("[G35.6,10.6 Stranglethorn Vale]Walk among the tents of Nesingwary's camp for Krazek: [QC201 Investigate the Camp]",
             '[G35.6,10.6 Stranglethorn Vale]네싱워리 야영지 천막 사이를 둘러보세요: [QC201 야영지 조사]'),
            ('[G36.6,13.6 Stranglethorn Vale]River Crocolisks lie along the river below the camp: take their skins while you hunt the young tigers: [QC575 Supply and Demand]',
             '[G36.6,13.6 Stranglethorn Vale]야영지 아래 강가의 민물 악어를 새끼 호랑이와 함께 잡아 가죽을 모으세요: [QC575 민물 악어 가죽]'),
        ]),
        # the Stranglethorn Tigers east of the camp, by the geologists (Polestar's way): one trip east, then west
        ('[G31,14.4 Stranglethorn Vale]Kill Stranglethorn Tigers', ('sub', '[G31,14.4 Stranglethorn Vale]', '[G45,15 Stranglethorn Vale]')),
        ('Kill Panthers to complete: [QC191 Panther Mastery]', [
            ('[G46.3,21.4 Stranglethorn Vale]The Venture Co. Geologists at the eastern camps by Lake Nazferiti carry Tumbled Crystals (stay clear of the Agents by the house in the west): [QC213 Hostile Takeover]',
             '[G46.3,21.4 Stranglethorn Vale]나즈페리티 호수 동쪽 야영지의 투자개발회사 지질학자에게서 굴러다니는 수정을 모으세요 (서쪽 건물 옆 요원은 피하세요): [QC213 적대적 탈취]'),
        ]),
        ('The trolls elsewhere are level 36-37 and harder. Complete the quest: [QC581', [
            ('[G29.8,21.4 Stranglethorn Vale]Keep killing Bloodscalp trolls for their ears: [QC189 Bloodscalp Ears]',
             '[G29.8,21.4 Stranglethorn Vale]붉은머리부족 트롤을 잡아 귀를 모으세요: [QC189 붉은머리부족의 귀]'),
        ]),
        ('[G27.6,17.4 Stranglethorn Vale]Kill Stranglethorn Raptors', [
            ('[G31.5,12.9 Stranglethorn Vale]On the walk west, click the Thoroughly Scavenged Supplies by the path: [QA97328 Anything of Value] (new in Forever)',
             '[G31.5,12.9 Stranglethorn Vale]서쪽으로 가는 길가의 뒤져진 보급품을 클릭해 퀘스트 수락: [QA97328 돈 될 만한 물건] (포에버 신규)'),
            ('[G24,16 Stranglethorn Vale]Kill the Crystal Spine Basilisks on the rocks: [QC605 Singing Blue Shards]',
             '[G24,16 Stranglethorn Vale]바위 위 수정가시 바실리스크를 처치하세요: [QC605 노래하는 수정 조각]'),
        ]),
        ('[G24,22 Stranglethorn Vale]Swim to this spot.', [
            ("[G23.5,12.8 Stranglethorn Vale]At the east edge of the Ruins of Zul'Kunda, accept from Zimmix Sputterspark: [QA97329 Where's the Key?] (new in Forever)",
             '[G23.5,12.8 Stranglethorn Vale]줄쿤다 폐허 동쪽 끝 지믹스 스퍼터스파크에게 퀘스트 수락: [QA97329 열쇠는 어디에?] (포에버 신규)'),
            ('[G24.3,12.2 Stranglethorn Vale]Pick up the Stolen Shipments in the southern ruins by Zimmix: [QC97328 Anything of Value]',
             '[G24.3,12.2 Stranglethorn Vale]지믹스 옆 남쪽 폐허의 도난당한 화물을 주우세요: [QC97328 돈 될 만한 물건]'),
            ('The Bloodscalp Scouts, Hunters and Mystics carry the Primitive Key; their ears count for Kebok too: [QC97329 Where\'s the Key?]',
             '붉은머리부족 정찰병·사냥꾼·신비술사가 원시 열쇠를 떨어뜨립니다 (귀도 같이 모입니다): [QC97329 열쇠는 어디에?]'),
            ("[G23.5,12.8 Stranglethorn Vale]Turn in to Zimmix: [QT97329 Where's the Key?]",
             '[G23.5,12.8 Stranglethorn Vale]지믹스에게 퀘스트 완료: [QT97329 열쇠는 어디에?]'),
            ("[G23.5,12.8 Stranglethorn Vale]Then accept: [QA97331 Zimmix's Great Escape]",
             '[G23.5,12.8 Stranglethorn Vale]이어서 퀘스트 수락: [QA97331 지믹스의 대탈출]'),
            ("[G26.8,11.4 Stranglethorn Vale]Escort Zimmix out of the ruins and keep him alive: [QC97331 Zimmix's Great Escape]",
             '[G26.8,11.4 Stranglethorn Vale]지믹스를 폐허 밖까지 호위하세요: [QC97331 지믹스의 대탈출]'),
        ]),
        # first visit ends at Booty Bay (the hand-ins), then the boat to Ratchet and a flight to Orgrimmar for Desolace
        ("[G32.4,29.2 Stranglethorn Vale]Take the zeppelin to Orgrimmar from the Grom'gol zeppelin tower.", [
            ('[G32.4,29.2 Stranglethorn Vale][F Booty Bay]Fly to Booty Bay.[OC]',
             '[G32.4,29.2 Stranglethorn Vale][F 무법항]으로 비행하세요.[OC]'),
            ('[G28.2,76.2 Stranglethorn Vale]Turn in to Drizzlik: [QT575 Supply and Demand]',
             '[G28.2,76.2 Stranglethorn Vale]드리즐릭에게 퀘스트 완료: [QT575 민물 악어 가죽]'),
            ('[G28.2,76.2 Stranglethorn Vale]Then accept from Drizzlik: [QA577 Some Assembly Required] (Snapjaw skins on the next visit)',
             '[G28.2,76.2 Stranglethorn Vale]이어서 드리즐릭에게 퀘스트 수락: [QA577 무쇠턱 악어 가죽] (다음 방문에서 완수)'),
            ('[G27.1,77.2 Stranglethorn Vale]Turn in to Crank Fizzlebub: [QT605 Singing Blue Shards]',
             '[G27.1,77.2 Stranglethorn Vale]크랭크 피즐버브에게 퀘스트 완료: [QT605 노래하는 수정 조각]'),
            ('[G27,77.1 Stranglethorn Vale]Turn in to Kebok: [QT189 Bloodscalp Ears]',
             '[G27,77.1 Stranglethorn Vale]케복에게 퀘스트 완료: [QT189 붉은머리부족의 귀]'),
            ('[G27,77.1 Stranglethorn Vale]Turn in to Kebok: [QT213 Hostile Takeover]',
             '[G27,77.1 Stranglethorn Vale]케복에게 퀘스트 완료: [QT213 적대적 탈취]'),
            ('[G27,77.1 Stranglethorn Vale]Turn in to Krazek: [QT201 Investigate the Camp]',
             '[G27,77.1 Stranglethorn Vale]크라젝에게 퀘스트 완료: [QT201 야영지 조사]'),
            ('[G26.8,73.6 Stranglethorn Vale]On the pier, turn in to Wharfmaster Lozgil: [QT97328 Anything of Value]',
             '[G26.8,73.6 Stranglethorn Vale]부두의 부두관리인 로즈길에게 퀘스트 완료: [QT97328 돈 될 만한 물건]'),
            ("[G26.8,73.6 Stranglethorn Vale]Turn in to Wharfmaster Lozgil: [QT97331 Zimmix's Great Escape]",
             '[G26.8,73.6 Stranglethorn Vale]부두관리인 로즈길에게 퀘스트 완료: [QT97331 지믹스의 대탈출]'),
            ('[G25.9,73.1 Stranglethorn Vale]Take the boat to Ratchet from the Booty Bay docks.[OC]',
             '[G25.9,73.1 Stranglethorn Vale]무법항 부두에서 톱니항행 배를 타세요.[OC]'),
            ('[G63.1,37.2 The Barrens][F Orgrimmar]In Ratchet, fly to Orgrimmar.[OC]',
             '[G63.1,37.2 The Barrens][F 오그리마]톱니항에서 오그리마로 비행하세요.[OC]'),
        ]),
        ("[G32.4,29.2 Stranglethorn Vale]Take the zeppelin to Orgrimmar from the Grom'gol zeppelin tower.", None),
    ],
}

RUN_IF_NO_FP = re.compile(r"if you have the flight path|no flight path|don't have the flight path|or run\b", re.I)
report = collections.Counter()
notes_log = []


def body(path):
    s = open(path, encoding='utf-8').read()
    a = s.index('Guidelime.registerGuide([[') + len('Guidelime.registerGuide([[')
    b = s.rindex(']]')
    return s[a:b].split('\n')


def tokens(line):
    """-> [('text', s) | ('tag', code, arg)]; a bracket that is no tag stays text."""
    out, pos = [], 0
    for m in TAG.finditer(line):
        code, arg = m.group(1), m.group(2)
        ok = True
        if code in ('G', 'L'):
            ok = COORD.match(arg) is not None
        elif code in ('O', 'OC', 'T', 'V', 'R'):
            ok = arg.strip() == ''
        elif code in ('QA', 'QT', 'QC', 'QS', 'Q'):
            ok = re.match(r'^\s*\d+', arg) is not None
        elif code == 'XP':
            ok = re.match(r'^\d', arg) is not None
        elif code == 'A':
            names = [n.strip().lower() for n in arg.split(',') if n.strip()]
            ok = bool(names) and all(n in RACES or n in CLASSES for n in names)
        elif code in ('F', 'P', 'H', 'S'):
            ok = arg.startswith(' ') and arg.strip() != ''
        if not ok:
            continue
        if m.start() > pos:
            out.append(('text', line[pos:m.start()]))
        out.append(('tag', code, arg))
        pos = m.end()
    if pos < len(line):
        out.append(('text', line[pos:]))
    return out


LEVEL12 = ('! At level 12 we recommend moving on to the 12-25 Nood guide: skip the steps left here (or pick 12-25 Nood in Polestar\'s guide menu). Quests you leave undone here give no reputation.',
           '※ 12레벨이 되면 12-25 Nood 가이드로 넘어가는 것을 권장합니다. 남은 단계를 건너뛰면 이어서 12-25 가 열립니다 (Polestar 가이드 메뉴에서 "12-25 Nood"를 골라도 됩니다). 여기 남긴 퀘스트의 평판은 받지 못합니다.')
# The last step of a starting guide: wait for level 12, so the guide does not end (and chain into 12-25) before it.
END12 = ('Reach level 12; then the 12-25 Nood guide follows.',
         '12레벨이 되면 12-25 Nood 가이드로 이어집니다. 아직이라면 근처에서 사냥하세요.')


def clean(s):
    s = re.sub(r'\|c[0-9A-Fa-f]{8}', '', s).replace('|r', '').replace('|', '')
    s = re.sub(r'\((확인했으면 눌러 닫기|click to close once checked|click to close)\)', '', s)
    s = re.sub(r'\(\s*\)', '', s)
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r'\s+([.,:;)])', r'\1', s)
    return s


def display(toks, spaced=False):
    parts = []
    n = len(toks)
    for i, t in enumerate(toks):
        if t[0] == 'text':
            parts.append(t[1])
        else:
            code, arg = t[1], t[2]
            word = None
            if code in ('QA', 'QT', 'QC', 'QS', 'Q'):
                word = re.sub(r'^\s*\d+(,\d+)?\s*', '', arg)
            elif code in ('F', 'P', 'H', 'S'):
                word = arg.strip()
                rest = ''.join(x[1] for x in toks[i + 1:] if x[0] == 'text').strip()
                before = ''.join(x[1] for x in toks[:i] if x[0] == 'text').rstrip()
                if not rest and before and before[-1] in '.)!':
                    word = None
            elif code == 'XP':
                word = re.sub(r'^\S+\s*', '', arg)
            if word:
                if spaced:
                    prev = parts[-1] if parts else ''
                    nxt = toks[i + 1][1] if i + 1 < n and toks[i + 1][0] == 'text' else ''
                    if prev and (prev[-1].isalnum() or prev[-1] in ',:'):
                        word = ' ' + word
                    if nxt and nxt[0].isalnum():
                        word = word + ' '
                parts.append(word)
    return clean(''.join(parts))


def bare(toks):
    """The line's own words without quest titles: is there a tip worth showing?"""
    parts = [t[1] for t in toks if t[0] == 'text']
    s = clean(''.join(parts))
    s = re.sub(r'(?i)\b(accept|turn in|turn it in|finish|work on|then|next|also|and|the follow-up|to)\b', '', s)
    s = re.sub(r'(수락|완료|퀘스트|이어서|그리고|진행|마무리|하세요|:)', '', s)
    s = re.sub(r'[\s.,:;\-—·()]+', '', s)
    return s


class Line:
    def __init__(self, en, ko):
        self.en_raw, self.ko_raw = en, ko
        self.t = tokens(en)
        self.tk = tokens(ko) if ko is not None else self.t
        self.codes = [t[1] for t in self.t if t[0] == 'tag']
        self.en = display(self.t, True)
        self.ko = display(self.tk) if ko is not None else self.en
        if 'Guidelime' in en and 'D' not in self.codes:
            self.en, self.ko = LEVEL12
        self.oc = 'OC' in self.codes
        self.opt = 'O' in self.codes
        races, classes = [], []
        for t in self.t:
            if t[0] == 'tag' and t[1] == 'A':
                for n in t[2].split(','):
                    n = n.strip().lower()
                    if n in RACES and RACES[n] not in races:
                        races.append(RACES[n])
                    elif n in CLASSES and CLASSES[n] not in classes:
                        classes.append(CLASSES[n])
        self.only = None
        if races or classes:
            self.only = {}
            if classes:
                self.only['classes'] = classes
            if races:
                self.only['races'] = races

    def tags(self, *codes):
        return [t for t in self.t if t[0] == 'tag' and t[1] in codes]

    def ko_title(self, qid, fallback):
        for t in self.tk:
            if t[0] == 'tag' and t[1] in ('QA', 'QT', 'QC', 'Q', 'QS'):
                m = re.match(r'^\s*(\d+)(?:,\d+)?\s*(.*)$', t[2])
                if m and int(m.group(1)) == qid and m.group(2).strip():
                    return m.group(2).strip()
        return fallback


# ---- Lua writer -----------------------------------------------------------------------------------------
def lstr(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\r', '') + '"'


class T:
    def __init__(self, en, ko=None):
        self.en, self.ko = en, ko if (ko and ko != en) else None

    def lua(self):
        return 'T(%s, %s)' % (lstr(self.en), lstr(self.ko)) if self.ko else lstr(self.en)


class Raw:
    def __init__(self, s):
        self.s = s


def lua(v, ind=0):
    if isinstance(v, T):
        return v.lua()
    if isinstance(v, Raw):
        return v.s
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return ('%.2f' % v).rstrip('0').rstrip('.')
    if isinstance(v, str):
        return lstr(v)
    if isinstance(v, list):
        return '{ ' + ', '.join(lua(x) for x in v) + ' }' if v else '{}'
    if isinstance(v, dict):
        return '{ ' + ', '.join('%s = %s' % (k, lua(x)) for k, x in v.items()) + ' }'
    raise TypeError(type(v))


# ---- places ---------------------------------------------------------------------------------------------
def place(mp, x, y):
    d = {'map': mp, 'x': round(x, 2), 'y': round(y, 2)}
    if db.is_era(mp):
        d['f'] = 'e'
    return d


def nearest_cluster(refs, here, prefer_map=None):
    """refs: entity refs -> the cluster nearest `here` (map, x, y), else one on prefer_map, else any."""
    best = None
    for ref in refs:
        e = db.entity(ref)
        if not e:
            continue
        for mp, era, x, y, r in e[1]:
            if here and mp == here[0]:
                score = dist((x, y), (here[1], here[2]))
            elif prefer_map and mp == prefer_map:
                score = 1000
            else:
                score = 5000
            if best is None or score < best[0]:
                best = (score, ref, mp, x, y)
    return best


def objective_refs(q):
    refs = []
    for kind, id, cnt in q['objs']:
        if kind == 1:
            refs.append(id)
        elif kind == 3:
            refs.append(-id)
        elif kind == 2:
            it = db.item(id)
            if it:
                srcs = sorted(it[1], key=lambda s: -s[1])[:4]
                refs += [s[0] for s in srcs]
                refs += [-o[0] for o in sorted(it[2], key=lambda s: -s[1])[:3]]
    return refs


def spot(st):
    """Where a step happens: its first goal with a place."""
    for g in st['goals']:
        if 'map' in g and 'x' in g:
            return (g['map'], g['x'], g['y'])
    return None


def far(a, b):
    """Rough travel between two places, in map percent; another map counts as a long trip."""
    if a is None or b is None:
        return 0.0
    if a[0] != b[0]:
        return 60.0
    return ((a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5


class Guide:
    def __init__(self, stem, slug, races, zone, zone_name):
        self.stem, self.slug, self.races = stem, slug, races
        self.zone, self.zone_name = zone, zone_name
        en, ko = body('%s/%s_en.lua' % (SRC, stem)), body('%s/%s.lua' % (SRC, stem))
        if len(en) == len(ko):
            for anchor, lines in PATCHES.get(stem, []):
                at = next((i for i, l in enumerate(en) if anchor in l), None)
                if at is None:
                    notes_log.append('PATCH %s: anchor %r not found' % (stem, anchor))
                    continue
                if lines is None:  # a line the route never finishes: taken out
                    del en[at], ko[at]
                    report['lines taken out'] += 1
                    continue
                if isinstance(lines, tuple) and lines[0] == 'cut':  # ('cut', end): this line through the next one with end
                    stop = next(j for j in range(at, len(en)) if lines[1] in en[j])
                    del en[at:stop + 1], ko[at:stop + 1]
                    report['lines taken out'] += stop + 1 - at
                    continue
                if isinstance(lines, tuple):  # ('sub', old, new): the same text change in both languages
                    _, a, b = lines
                    en[at], ko[at] = en[at].replace(a, b), ko[at].replace(a, b)
                    report['lines corrected from the game data'] += 1
                    continue
                en[at:at] = [a for a, _ in lines]
                ko[at:at] = [b for _, b in lines]
                report['lines added for the official quest order'] += len(lines)
        if len(en) != len(ko):
            notes_log.append('%s: Korean and English files have different line counts; English text used' % stem)
            ko = [None] * len(en)
        else:
            ko = list(ko)
            for i, (a, b) in enumerate(zip(en, ko)):
                ca = [t[1] for t in tokens(a) if t[0] == 'tag']
                cb = [t[1] for t in tokens(b) if t[0] == 'tag']
                if ca != cb:
                    notes_log.append('%s line %d: tags differ between Korean and English, English used\n  EN %s\n  KO %s' % (stem, i + 1, a[:160], b[:160]))
                    ko[i] = None
        self.lines = [Line(a, b) for a, b in zip(en, ko)]
        self.autoskip = any('BalConAutoSkip' in l.en_raw for l in self.lines)
        self.steps = []
        self.pending = []  # {'goal': {...}, 'only': ..., 'sticky': bool}
        self.cur_map = zone
        self.here = None
        self.title = self.next = self.desc = None
        self.min = self.max = None
        self.labels = set()  # quests whose turn-in step carries the label q<id>
        self.clean_block = {}  # line index -> level
        self.find_clean()

    def find_clean(self):
        for q, lvl in CLEAN:
            at = None
            for i, l in enumerate(self.lines):
                if l.opt and any(re.match(r'^\s*%d\b' % q, t[2]) for t in l.tags('QA')):
                    at = i
                    break
            if at is None:
                continue
            s = e = at
            while s > 0 and self.lines[s - 1].opt:
                s -= 1
            while e < len(self.lines) - 1 and self.lines[e + 1].opt:
                e += 1
            for i in range(s, e + 1):
                self.clean_block[i] = lvl

    # -- coordinates
    def coord(self, arg):
        m = COORD.match(arg)
        x, y, zone = float(m.group(1)), float(m.group(2)), m.group(3).strip()
        if zone:
            mp = db.zones.get(zone)
            if mp is None:
                report['unknown zone ' + zone] += 1
                return None
            self.cur_map = mp
        return (self.cur_map, x, y)

    def gate(self, qid):
        if not self.autoskip:
            return None
        return chain_gate(qid)

    def emit(self, step, holding=True, block=None):
        """block: the level of the "before level N" stretch the step belongs to, or None."""
        step['_block'] = block
        whens = step.get('when') or []
        step['_gated'] = any(not (w['k'] == 'level' and w['op'] == '<' and w['n'] == block) for w in whens)
        step['_holds'] = holding
        if holding:
            aud = step.get('only')
            keep = []
            for p in self.pending:
                if p['block'] != block:
                    if p['block'] is None:
                        keep.append(p)  # waits for the stretch to end
                    continue  # a note of a stretch that is over: dropped with it
                fits = aud is None or p['only'] == aud
                if fits and not (p['sticky'] and step['_gated']):
                    self.attach(step, p, front=True)
                else:
                    keep.append(p)
            self.pending = keep
        if step.get('along') and step.get('note') and step['goals']:
            step['goals'][0] = dict(step['goals'][0], note=step.pop('note'))
        self.steps.append(step)

    def attach(self, step, p, front):
        g = dict(p['goal'])
        if p['only'] and step.get('only') is None:
            g['only'] = p['only']
        if front:
            step['goals'].insert(len([x for x in step['goals'] if x.get('_pre')]), dict(g, _pre=True))
        else:
            step['goals'].append(g)

    def add_pending(self, goal, only, sticky, block):
        p = {'goal': goal, 'only': only, 'sticky': sticky, 'block': block}
        if sticky and goal['t'] == 'note':
            # a heading or a warning: if the step after it may be left out, show it on the step before
            self.pending.append(dict(p, _back=len(self.steps)))
        else:
            self.pending.append(p)

    def settle(self):
        """Headings still waiting behind a step that may be left out go to the step before them."""
        keep = []
        for p in self.pending:
            at = p.get('_back')
            if at is None or len(self.steps) <= at:
                keep.append(p)
                continue
            nxt = self.steps[at]
            if not (nxt['_holds'] and nxt['_gated'] or not nxt['_holds'] or nxt['_block'] != p['block'] or (nxt.get('only') and nxt.get('only') != p['only'])):
                keep.append(p)
                continue
            home = None
            for k in range(at - 1, max(-1, at - 8), -1):
                st = self.steps[k]
                if st['_holds'] and not st['_gated'] and st['_block'] == p['block'] and (st.get('only') is None or st.get('only') == p['only']):
                    home = st
                    break
            if home is not None:
                self.attach(home, p, front=False)
            else:
                keep.append(dict(p, _back=None))
        self.pending = keep

    def note(self, line, sticky=None, block=None):
        if not line.en:
            return
        if sticky is None:
            sticky = bool(IMPORTANT.match(line.en))
        self.add_pending({'t': 'note', 'text': T(line.en, line.ko)}, line.only, sticky, block)

    def quest_goal(self, verb, qid, title_en, line, pos, obj=None):
        q = db.quest(qid)
        title_en = title_en or (q and q['title']) or ('Quest %d' % qid)
        g = {'t': verb, 'quest': qid, 'title': T(title_en, line.ko_title(qid, title_en))}
        if q and q['level'] and verb == 'accept':
            g['qlvl'] = int(q['level'])
        loc = None
        if verb in ('accept', 'turnin'):
            refs = (q['start'] if verb == 'accept' else q['finish']) if q else []
            near = nearest_cluster(refs, pos or self.here, q and q['zone']) if refs else None
            if pos:
                loc = pos
                g['_w'] = True
                if near and near[2] == pos[0] and dist((near[3], near[4]), (pos[1], pos[2])) <= 4:
                    self.name_entity(g, near[1])
                    report['%s: giver named' % verb] += 1
                elif near:
                    report['%s: written place kept, data differs' % verb] += 1
            elif near:
                loc = (near[2], near[3], near[4])
                self.name_entity(g, near[1])
                report['%s: place from data' % verb] += 1
                if self.here and near[2] != self.here[0]:
                    notes_log.append('PLACE %s %s %d %s: data says map %d %.1f,%.1f; last place was map %d' % (self.stem, verb, qid, title_en, near[2], near[3], near[4], self.here[0]))
            elif q and verb == 'accept' and q['startItem']:
                si = q['startItem'][0] if isinstance(q['startItem'], list) else q['startItem']
                it = db.item(int(si))
                g['item'] = int(si)
                g['itemName'] = it[0] if it else title_en
                report['accept: starts from an item'] += 1
            else:
                report['%s: no place' % verb] += 1
        else:
            if pos:
                loc = pos
                g['_w'] = True
            elif q:
                near = nearest_cluster(objective_refs(q), self.here, q['zone'])
                if near and near[0] < 5000:
                    loc = (near[2], near[3], near[4])
                    report['complete: place from data'] += 1
                else:
                    report['complete: no place'] += 1
            else:
                report['complete: no place'] += 1
        if loc:
            g.update(place(*loc))
            self.here = loc
        return g

    def name_entity(self, g, ref):
        e = db.entity(ref)
        if not e:
            return
        if ref > 0:
            g['npc'], g['npcName'] = ref, e[0]
        else:
            g['object'], g['objName'] = -ref, e[0]

    def objective_goal(self, qid, oi, title_en, line, pos):
        """[QC id,n]: that one objective, where the data names it."""
        q = db.quest(qid)
        if q and 1 <= oi <= len(q['objs']):
            # `oi` is the quest log's number (Guidelime's); find the objective these tables list under it
            mine = next((j for j in range(1, len(q['objs']) + 1) if log_index(qid, j) == oi), oi)
            kind, id, cnt = q['objs'][mine - 1]
            base = {'quest': qid, 'oi': oi, 'title': T(title_en, line.ko_title(qid, title_en))}
            if kind == 1 and db.entity(id):
                g = dict(t='kill', target=db.entity(id)[0], npc=id, count=cnt, **base)
            elif kind == 2 and db.item(id):
                g = dict(t='collect', item=id, itemName=db.item(id)[0], count=cnt, **base)
            elif kind == 3 and db.entity(-id):
                g = dict(t='interact', object=id, objName=db.entity(-id)[0], **base)
            else:
                return None
            loc = pos
            if pos:
                g['_w'] = True
            if not loc:
                refs = [id] if kind == 1 else [-id] if kind == 3 else objective_refs(dict(objs=[(kind, id, cnt)]))
                near = nearest_cluster(refs, self.here, q['zone'])
                if near and near[0] < 5000:
                    loc = (near[2], near[3], near[4])
            if loc:
                g.update(place(*loc))
                self.here = loc
            report['objective goals'] += 1
            return g
        return None

    def convert(self):
        for idx, line in enumerate(self.lines):
            raw = line.en_raw.strip()
            if not raw or raw.startswith('--'):
                continue
            codes = line.codes
            if 'D' in codes:
                def short(x):
                    x = re.sub(r'^(BalCon Dungeon Leveling|발컨 던전 레벨업)[^—]*—\s*', '', clean(x))
                    return x if len(x) <= 230 else x[:228].rstrip() + '…'
                kd = [t for t in line.tk if t[0] == 'tag' and t[1] == 'D']
                self.desc = T(short(line.tags('D')[0][2]), short(kd[0][2]) if kd else None)
                continue
            if 'GA' in codes:
                continue
            if 'N' in codes and 'NX' not in codes:
                n_en = line.tags('N')[0][2].strip()
                n_ko = [t for t in line.tk if t[0] == 'tag' and t[1] == 'N'][0][2].strip()
                m = re.match(r'^(\d+)-(\d+)\s*(.*)$', n_en)
                self.min, self.max = int(m.group(1)), int(m.group(2))
                self.title = T(n_en.replace('BalCon', 'Nood'), n_ko.replace('발컨', 'Nood'))
                continue
            if 'NX' in codes:
                self.next = line.tags('NX')[0][2].strip()
                continue
            self.convert_line(idx, line)
            self.settle()
        # texts left over go to the last step that holds
        if self.pending:
            for step in reversed(self.steps):
                if step['_holds'] and not step.get('when'):
                    for p in self.pending:
                        g = dict(p['goal'])
                        if p['only']:
                            g['only'] = p['only']
                        step['goals'].append(g)
                    break
            self.pending = []
        self.merge_runs()
        before = self.path_length()
        self.fix_prereqs()
        notes_log.append('PATH %s: %.0f -> %.0f map-percent' % (self.stem, before, self.path_length()))
        # a starting guide ends at level 12: its BalCon level-12 lines are "with the next step", so without a step
        # that holds the guide ended (and Polestar moved on) at level 11, as soon as the last quest step was done
        if self.races and self.max == 12:
            last = self.steps[-1] if self.steps else None
            if not (last and not last.get('along') and not last.get('when') and not last.get('only')
                    and [g['t'] for g in last['goals']] == ['level'] and last['goals'][0]['level'] >= 12):
                self.steps.append({'note': T(*END12), 'goals': [{'t': 'level', 'level': 12}], '_holds': True})
                report['level-12 step at the end of a starting guide'] += 1
        # an along step is listed until its quest's turn-in step, when a later step carries that label
        for i, st in enumerate(self.steps):
            for qid in st.get('_until') or []:
                lab = 'q%d' % qid
                if any(x.get('label') == lab for x in self.steps[i + 1:]):
                    st['until'] = lab
                    break

    def path_length(self):
        n, prev = 0.0, None
        for st in self.steps:
            p = spot(st)
            if p and not st.get('along'):
                n += far(prev, p)
                prev = p
        return n

    def unlocked_at(self, qid, last):
        """The step whose hand-in makes this quest available (None: nothing in this guide to wait for).
        A starting guide has no guide before it, so the game data's own lists decide; later guides go by what
        lint reported, which knows the guides chaining into them."""
        at = []
        q = db.quest(qid)
        if self.races and q:
            have = [last[p] for p in q['preAll'] if p in last]
            if have:
                at.append(max(have))
            some = [last[p] for p in q['pre'] if p in last]
            if some and len(some) == len(q['pre']):
                at.append(min(some))
        if qid in PREREQ and not at:
            have = [last[p] for p in PREREQ[qid] if p in last]
            if have:
                at.append(max(have))
        return max(at) if at else None

    def fix_prereqs(self):
        """A quest taken before its prerequisite is handed in (as Polestar's data and its own guides order them) moves to
        right after that hand-in: the accept, and any of the quest's own steps that came before that point."""
        def quests(st):
            return {g['quest'] for g in st['goals'] if 'quest' in g}
        for _ in range(300):
            last = {}  # quest -> the step of its first hand-in (the later twin of a level-rule pair counts with it)
            for i, st in enumerate(self.steps):
                for g in st['goals']:
                    if g['t'] == 'turnin':
                        q0 = g['quest']
                        if q0 not in last or (last[q0] == i - 1 and st.get('when')):
                            last[q0] = i
            move = None
            for i, st in enumerate(self.steps):
                for g in st['goals']:
                    if g['t'] != 'accept':
                        continue
                    target = self.unlocked_at(g['quest'], last)
                    if target is not None and target > i:
                        move = (g['quest'], i, target)
                        break
                if move:
                    break
            if not move:
                break
            q, first, target = move
            taken, kept, cut = [], [], None
            for i, st in enumerate(self.steps):
                if first <= i <= target and q in quests(st):
                    mine = [g for g in st['goals'] if g.get('quest') == q]
                    rest = [g for g in st['goals'] if g.get('quest') != q]
                    if any('quest' in g for g in rest):  # shared with other quests: split this quest's goals off
                        st['goals'] = rest
                        new = {k: v for k, v in st.items() if k not in ('goals', 'note', 'label')}
                        new['goals'] = mine
                        taken.append(new)
                        kept.append(st)
                    else:
                        taken.append(st)
                    report['prerequisite order: steps moved'] += 1
                else:
                    kept.append(st)
                if i == target:
                    cut = len(kept)
            # the accept (and anything without a place) goes right after the hand-in; work and hand-in steps go where
            # the route passes closest from there on, before the quest's own later steps
            head = [st for st in taken if spot(st) is None or any(g['t'] == 'accept' for g in st['goals'])]
            tail = [st for st in taken if st not in head]
            kept[cut:cut] = head
            lo = cut + len(head)
            for st in tail:
                hi = next((j for j in range(lo, len(kept)) if q in quests(kept[j])), len(kept))
                hi = min(hi, lo + 60)
                best, cost = lo, None
                for j in range(lo, hi + 1):
                    a = next((spot(kept[k]) for k in range(j - 1, -1, -1) if spot(kept[k])), None)
                    b = next((spot(kept[k]) for k in range(j, len(kept)) if spot(kept[k])), None)
                    # never between a step and its level-rule twin, or into a run of gated steps
                    if 0 < j < len(kept) and kept[j].get('when') and kept[j - 1].get('when') and quests(kept[j]) == quests(kept[j - 1]):
                        continue
                    c = far(a, spot(st)) + far(spot(st), b) - far(a, b)
                    if cost is None or c < cost - 0.05:
                        best, cost = j, c
                kept.insert(best, st)
                if best > lo:
                    report['prerequisite order: steps placed further along the route'] += 1
                lo = best + 1
            self.steps = kept
            report['prerequisite order: quests moved'] += 1
            notes_log.append('PREREQ %s: quest %d now follows the turn-in of %s (was step %d, hand-in at step %d; %d steps: %s)' % (self.stem, q, (db.quest(q) or {}).get('preAll') or (db.quest(q) or {}).get('pre') or PREREQ.get(q), first, target, len(taken), '+'.join(g['t'] for st in taken for g in st['goals'] if g.get('quest') == q)))

    def merge_runs(self):
        """Quest work with no place of its own in a row (inside a dungeon): one step, every goal open together."""
        def plain(st):
            if not st['_holds'] or st.get('when') or st.get('only') or st.get('along') or len(st['goals']) != 1:
                return False
            g = st['goals'][0]
            return g['t'] in ('accept', 'turnin', 'complete', 'kill', 'collect', 'interact') and 'map' not in g and not g.get('optional')
        out, run = [], []

        def flush():
            if len(run) >= 2:
                goals = []
                for st in run:
                    g = dict(st['goals'][0])
                    if st.get('note'):
                        g['note'] = st['note']
                    goals.append(g)
                out.append({'goals': goals, '_holds': True, '_block': None, '_gated': False})
                report['steps merged into dungeon checklists'] += len(run)
            else:
                out.extend(run)
            run.clear()
        for st in self.steps:
            if plain(st) and len(run) < 8:
                run.append(st)
            else:
                flush()
                if plain(st):
                    run.append(st)
                else:
                    out.append(st)
        flush()
        self.steps = out

    def convert_line(self, idx, line):
        codes = line.codes
        block = self.clean_block.get(idx)
        opt = line.opt and block is None
        when_block = [{'k': 'level', 'op': '<', 'n': block}] if block else None
        # coordinates in order of appearance
        positions = []  # (token index, pos)
        for i, t in enumerate(line.t):
            if t[0] == 'tag' and t[1] == 'G':
                p = self.coord(t[2])
                if p:
                    positions.append((i, p))

        def pos_for(i):
            before = [p for j, p in positions if j < i]
            if before:
                return before[-1]
            return positions[0][1] if positions else None

        qtags = [(i, t) for i, t in enumerate(line.t) if t[0] == 'tag' and t[1] in ('QA', 'QT', 'QC')]
        # a quest the game data offers to other races only: left out for this line's characters
        had = bool(qtags)
        aud = (line.only or {}).get('races') or self.races or ALL_RACES
        def offered(t):
            qid = int(re.match(r'^\s*(\d+)', t[2]).group(1))
            ok = qid not in RACE_ONLY or any(r in RACE_ONLY[qid] for r in aud)
            if not ok:
                report['left out: quest %d is for %s only' % (qid, '/'.join(RACE_ONLY[qid]))] += 1
            return ok
        qtags = [(i, t) for i, t in qtags if offered(t)]
        if had and not qtags:
            return
        tip = T(line.en, line.ko) if len(bare(line.t)) >= 6 else None

        def step_of(goals, when=None, extra=None):
            s = {}
            if tip:
                s['note'] = tip
            if line.only:
                s['only'] = line.only
            if when:
                s['when'] = when
            if extra:
                s.update(extra)
            s['goals'] = goals
            return s

        if qtags:
            report['lines with quests'] += 1
            accepts, completes, turnins = [], [], []
            for i, t in qtags:
                m = re.match(r'^\s*(\d+)(?:,(\d+))?\s*(.*)$', t[2])
                qid, oi, title = int(m.group(1)), m.group(2), m.group(3).strip()
                pos = pos_for(i)
                if t[1] == 'QA':
                    accepts.append((qid, self.quest_goal('accept', qid, title, line, pos)))
                elif t[1] == 'QT':
                    turnins.append((qid, self.quest_goal('turnin', qid, title, line, pos)))
                else:
                    g = self.objective_goal(qid, int(oi), title, line, pos) if oi else None
                    if g is None:
                        if any(c[0] == qid and c[1]['t'] == 'complete' for c in completes):
                            continue
                        g = self.quest_goal('complete', qid, title, line, pos)
                    completes.append((qid, g))

            # optional or "with the next step": never hold the route. One step done along the way: take the quest
            # and do its work, listed until the route reaches the quest's turn-in.
            if (opt or line.oc) and not turnins:
                goals = []
                for qid, g in accepts:
                    g = dict(g, optional=True)
                    if not positions:
                        for k in ('map', 'x', 'y', 'f'):
                            g.pop(k, None)
                    goals.append(g)
                    report['optional goals'] += 1
                goals += [g for _, g in completes]
                self.emit(step_of(goals, when_block, {'along': True, '_until': [qid for qid, _ in accepts + completes]}), holding=False, block=block)
                report['along steps'] += 1
                return

            emitted = False
            # accepts: one step per level rule
            groups = collections.OrderedDict()
            for qid, g in accepts:
                groups.setdefault(self.gate(qid), []).append(g)
            for n, goals in groups.items():
                when = list(when_block or [])
                if n:
                    when.append({'k': 'level', 'op': '<', 'n': n})
                    report['accept steps with the level rule'] += 1
                self.emit(step_of(goals, when or None), block=block)
                emitted = True
            if completes:
                gates = [self.gate(qid) for qid, _ in completes]
                when = list(when_block or [])
                if all(gates):
                    when.append({'k': 'level', 'op': '<', 'n': max(gates)})
                self.emit(step_of([g for _, g in completes], when or None), block=block)
                emitted = True
            for qid, g in turnins:
                n = self.gate(qid)
                q = db.quest(qid)
                has_work = bool(q and q['objs'])
                if opt or line.oc or block:
                    k = 'complete' if has_work else 'onquest'
                    w = {'k': k, 'q': qid if k == 'complete' else [qid]}
                    extra = None
                    if qid not in self.labels:
                        self.labels.add(qid)
                        extra = {'label': 'q%d' % qid}
                    self.emit(step_of([g], [w], extra), block=block)
                    report['turn-ins only when you have it'] += 1
                elif n and has_work:
                    self.emit(step_of([g], [{'k': 'level', 'op': '<', 'n': n}]))
                    self.emit(step_of([dict(g)], [{'k': 'level', 'op': '>=', 'n': n}, {'k': 'complete', 'q': qid}]))
                    report['turn-ins with the level rule'] += 1
                elif n:
                    self.emit(step_of([g], [{'k': 'onquest', 'q': [qid]}]))
                    report['turn-ins only when you have it'] += 1
                else:
                    self.emit(step_of([g]))
                emitted = True
            return

        # ---- no quest on the line
        f = line.tags('F'); p = line.tags('P'); h = line.tags('H'); s = line.tags('S'); xp = line.tags('XP')
        if xp:
            spec = xp[0][2].split()[0]
            m = re.match(r'^(\d+)(?:([+\-.])(\d+))?$', spec)
            lvl, op, amt = int(m.group(1)), m.group(2), m.group(3)
            g = {'t': 'level', 'level': lvl}
            if op == '-':
                need = db.xp[lvl - 2]
                frac = round(1 - int(amt) / need, 2)
                g = {'t': 'level', 'level': lvl - 1}
                if 0 < frac < 1:
                    g['frac'] = frac
            elif op == '+':
                frac = round(int(amt) / db.xp[lvl - 1], 2)
                if 0 < frac < 1:
                    g['frac'] = frac
            elif op == '.':
                frac = float('0.' + amt)
                if 0 < frac < 1:
                    g['frac'] = frac
            if positions:
                g.update(place(*positions[0][1]))
                g['_w'] = True
                self.here = positions[0][1]
            if line.oc or opt:
                self.emit(step_of([g], when_block, {'along': True}), holding=False, block=block)
                report['along steps'] += 1
            else:
                self.emit(step_of([g], when_block), block=block)
            report['level goals'] += 1
            return
        if s:
            name = s[0][2].strip()
            inn = db.find_inn(name)
            if inn:
                g = {'t': 'sethome', 'location': inn['names'][0], 'area': inn['area'], 'npc': inn['npc'], 'map': inn['map'], 'x': inn['x'], 'y': inn['y']}
                if db.npc_name(inn['npc']):
                    g['npcName'] = db.npc_name(inn['npc'])
                if inn['era']:
                    g['f'] = 'e'
                self.here = (inn['map'], inn['x'], inn['y'])
                self.emit(step_of([g], when_block), block=block)
                report['sethome'] += 1
                return
            report['sethome: unknown inn ' + name] += 1
        if p:
            name = p[0][2].strip()
            node = db.find_taxi(name)
            if node:
                g = {'t': 'getfp', 'location': node['name'].split(',')[0], 'node': node['node']}
                loc = positions[0][1] if positions else (node['map'], node['x'], node['y'])
                g.update(place(*loc)) if positions else g.update({'map': node['map'], 'x': node['x'], 'y': node['y'], 'f': 'e'})
                self.here = loc
                self.emit(step_of([g], when_block), block=block)
                report['getfp'] += 1
                return
            report['getfp: unknown flight point ' + name] += 1
        if f:
            name = f[0][2].strip()
            node = db.find_taxi(name)
            if node:
                g = {'t': 'fly', 'location': node['name'].split(',')[0], 'node': node['node']}
                if RUN_IF_NO_FP.search(line.en_raw):  # BalCon: "if you don't have the flight path, run" — keep that
                    g['note'], g['keepnote'] = T('No flight path yet? Run there', '비행 지점이 없으면 달려가세요'), True
                inn = db.find_inn(name)
                if inn:
                    g['area'] = inn['area']
                self.here = (node['map'], node['x'], node['y'])
                self.cur_map = self.cur_map
                self.emit(step_of([g], when_block), block=block)
                report['fly'] += 1
                return
            report['fly: unknown flight point ' + name] += 1
        if h:
            name = h[0][2].strip()
            inn = db.find_inn(name)
            if inn and not opt:
                self.note(line, block=block)
                self.emit({'goals': [{'t': 'hearth', 'location': inn['names'][0], 'area': inn['area']}], **({'only': line.only} if line.only else {}),
                           **({'when': when_block} if when_block else {})}, holding=False, block=block)
                self.here = (inn['map'], inn['x'], inn['y'])
                report['hearth'] += 1
                return
            report['hearth as a note: ' + name] += 1
        if positions and not opt and not line.tags('T', 'V', 'R'):
            mp, x, y = positions[0][1]
            g = {'t': 'goto', 'r': 20}
            g.update(place(mp, x, y))
            self.here = positions[0][1]
            st = step_of([g], when_block)
            if 'note' not in st and line.en:
                st['note'] = T(line.en, line.ko)
            self.emit(st, block=block)
            report['goto steps'] += 1
            return
        self.note(line, block=block)
        report['notes'] += 1


def finish_goal(g):
    g = {k: v for k, v in g.items() if not k.startswith('_')}
    order = ['t', 'quest', 'title', 'item', 'itemName', 'target', 'npc', 'npcName', 'object', 'objName', 'count', 'oi', 'qlvl',
             'location', 'area', 'node', 'level', 'frac', 'text', 'map', 'x', 'y', 'f', 'r', 'optional', 'only', 'note']
    return {k: g[k] for k in order if k in g} | {k: v for k, v in g.items() if k not in order}


def write(guides):
    os.makedirs(OUT + '/' + FOLDER, exist_ok=True)
    by_min = {}
    for g in guides:
        by_min.setdefault(g.min, g)
    out = ['-- Nood Guide %s for Polestar. Written by its own converter from the Guidelime guide (not by `forge guide compile`).' % VERSION,
           '-- Nood 가이드 %s (Polestar용): Guidelime 가이드에서 자체 변환기로 만든 파일입니다.' % VERSION, '',
           'local KO = GetLocale and GetLocale() == "koKR"',
           'local function T(en, ko) if KO then return ko end return en end', '']
    stats = []
    for g in guides:
        nxt = None
        if g.next:
            m = re.match(r'^(\d+)-', g.next)
            for o in guides:
                if o.races is None and m and o.min == int(m.group(1)):
                    nxt = o
        d = collections.OrderedDict()
        d['id'] = '%s/%s' % (PACK_ID, g.slug)
        d['pack'] = PACK_ID
        d['title'] = g.title
        d['faction'] = 'Horde'
        if g.races:
            d['races'] = g.races
        d['minLevel'], d['maxLevel'] = g.min, g.max
        d['category'] = 'Leveling'
        d['folder'] = T('Nood Guide', 'Nood 가이드')
        if g.desc:
            d['why'] = g.desc
        d['zone'], d['zoneName'] = g.zone, g.zone_name
        if nxt:
            d['next'] = '%s/%s' % (PACK_ID, nxt.slug)
        d['author'] = 'AGI1 + Claude'
        d['version'] = 1
        out.append('-- Source: %s.lua (BalCon %s)' % (g.stem, SRC_VERSION))
        out.append('Polestar.RegisterGuide((function() return {')
        for k, v in d.items():
            out.append('\t%s = %s,' % (k, lua(v)))
        out.append('\tsteps = {')
        for st in g.steps:
            head = []
            for k in ('title', 'note', 'only', 'when', 'along', 'label'):
                if k in st:
                    head.append('%s = %s' % (k, lua(st[k])))
            out.append('\t\t{ ' + ', '.join(head) + (', ' if head else '') + 'goals = {')
            for goal in st['goals']:
                out.append('\t\t\t' + lua(finish_goal(goal)) + ',')
            out.append('\t\t} },')
        out.append('\t},')
        out.append('} end)())')
        out.append('')
        stats.append((d['id'], len(g.steps), sum(len(s['goals']) for s in g.steps)))
    open('%s/%s/Guides.lua' % (OUT, FOLDER), 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
    return stats


def main():
    guides = []
    for spec in GUIDES:
        g = Guide(*spec)
        g.convert()
        guides.append(g)
    stats = write(guides)
    for s in stats:
        print(s)
    for k, v in sorted(report.items()):
        print('%5d  %s' % (v, k))
    for n in notes_log:
        print('NOTE', n)
    json.dump({'stats': stats, 'report': dict(report)}, open(OUT + '/report.json', 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__' and not os.environ.get('NOOD_GUIDE_ONLY'):
    main()


# ---- the addon's other files ----------------------------------------------------------------------------
def write_addon():
    d = '%s/%s' % (OUT, FOLDER)
    w = lambda name, text: open('%s/%s' % (d, name), 'w', encoding='utf-8', newline='\n').write(text)
    w(FOLDER + '.toc', '''## Interface: 16001
## Title: Polestar Community: Nood Guide - Dungeon Leveling (Forever)
## Title-koKR: Polestar 커뮤니티: Nood 가이드 - 던전 레벨업 (포에버)
## Notes: Dungeon-focused Horde leveling 1-60 for Polestar. Korean or English text, chosen by your game language. Test build %(v)s.
## Notes-koKR: 던전 중심 호드 레벨업 1-60 (Polestar용). 시험판 %(v)s.
## Author: AGI1 + Claude
## Version: %(v)s
## Category: Polestar
## Group: Polestar
## Dependencies: Polestar
## SavedVariables: NoodGuideDB
## X-Polestar-Pack: %(id)s
## X-Polestar-Format: 5
## X-Polestar-Needs: 0.3.0
## X-License: All rights reserved
## X-Curse-Project-ID: 1801649
## X-Website: https://github.com/ebfks1/Nood_Guide_Polstart_Horde_Forever
# Written by its own converter from the BalCon Guidelime guide, following Polestar's docs/PACK_FORMAT.md. Not built by `forge guide compile`.

Pack.lua
MapFrames.lua
Guides.lua
Setup.lua
''' % {'v': VERSION, 'id': PACK_ID})
    w('Pack.lua', '''-- Nood Guide %(v)s for Polestar: the pack's registration (docs/PACK_FORMAT.md, RegisterPack).
local ADDON = ...
local KO = GetLocale and GetLocale() == "koKR"
Polestar.RegisterPack({
	addon = ADDON, id = "%(id)s", format = 5,
	title = KO and "Nood 가이드 - 던전 레벨업 (포에버)" or "Nood Guide - Dungeon Leveling (Forever)",
	author = "AGI1 + Claude", version = "%(v)s", license = "All rights reserved",
	website = "https://github.com/ebfks1/Nood_Guide_Polstart_Horde_Forever",
	source = KO and "발컨 Guidelime 가이드 %(sv)s 참고" or "Based on the BalCon Guidelime guide %(sv)s",
	notes = KO and "던전 중심 호드 레벨업 1-60" or "Dungeon-focused Horde leveling 1-60",
})
''' % {'v': VERSION, 'id': PACK_ID, 'sv': SRC_VERSION})
    w('MapFrames.lua', '''-- This pack uses only maps Polestar already has frames for; nothing to add.
Polestar.RegisterMapFrames({ era = {} }, "%s")
''' % PACK_ID)
    w('Setup.lua', open(os.path.dirname(os.path.abspath(__file__)) + '/Setup.lua', encoding='utf-8').read().replace('@VERSION@', VERSION))


if __name__ == '__main__' and not os.environ.get('NOOD_GUIDE_ONLY'):
    write_addon()
