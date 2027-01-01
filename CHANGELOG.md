# Nood 가이드 — 변경 내역 / Changelog

## 1.0.23
- 지역 이동 전 알림 (호드, Polestar 기본 가이드로 레벨업할 때): 다음 지역으로 떠나기 전에 미리 받으면 좋은 퀘스트와 경매장에서 사 갈 아이템을 카드로 알려 줍니다. 기본 가이드가 따로 알려 주지 않는 것만 담았습니다.
  - 퀘스트 9개: 퀘스트를 주는 곳에 있을 때 뜨고, [화살표로 안내]를 누르면 그 NPC로 화살표가 바뀝니다.
  - 경매장 아이템 6묶음: 경매장이 있는 도시에 있을 때 뜨고, 가방과 은행에 이미 있는 만큼은 빼고 보여 줍니다.
  - 이미 했거나 레벨이 맞지 않는 퀘스트는 뜨지 않습니다. 카드의 [이 알림 끄기]로 끌 수 있고, 다시 켜려면 /nood 알림 을 입력하세요.
- 던전 탭 카드가 여러 개 밀려 있으면 하나에 답한 뒤 바로 다음 카드가 뜹니다 (예: 울다만 입장 카드 다음에 줄파락 선행 퀘스트 카드). 전에는 다음 레벨이나 다음 접속 때까지 기다려야 했습니다.

- "Before you go" cards (Horde, leveling with Polestar's own guides): before you move to the next zone, a card tells you about a quest worth taking where you are, or items worth buying at the auction house, that the guide itself does not mention.
  - 9 quests, shown where the quest is given, with a button that points the arrow there.
  - 6 sets of auction house items, shown in a city with an auction house; what your bags and bank already hold is left out.
  - Nothing shows for quests already done or not right for your level. Turn the cards off on the card itself; on again with /nood prep.
- Dungeon tab cards: when several are due, answering one brings the next right away instead of at the next level or login.

## 1.0.22
- 던전 탭 레벨을 "막보 레벨 − 3"으로 다시 맞췄습니다 (막보 레벨: Polestar 데이터, 포에버 신규 던전은 warcraft.wiki.gg).
  - 낮아짐: 달라란 33 → 30 (선행 퀘스트까지 30레벨에 한 탭으로), 가라앉은 도시 38 → 37, 가시덩굴 구릉 40 → 38, 크롤독 보루 43 → 42
  - 높아짐: 통곡의 동굴 18 → 19, 그림자송곳니 22 → 23, 검은심연 24 → 25, 발굴 현장 26 → 28, 수도원 묘지·도서관 31 → 32 (선행은 그대로 28), 수도원 무기고·대성당 38 → 39, 울다만 43 → 44, 아탈학카르 신전 51 → 52, 스트라솔름 58 → 59
  - 그대로: 성난불길 13, 가시덩굴 우리 30, 줄파락 45, 마라우돈 48, 검은바위 첨탑 57. 로데론의 폐허와 검은바위 나락(2번 나눠 도는 탭)은 바꾸지 않았습니다.
- 고침: 던전에서 나오는 등 탭이 바뀔 때, 예전에 이미 끝난 던전 탭(예: 가시덩굴 우리)에 "던전 탭을 마쳤습니다" 카드가 뜨던 문제. 이번 접속에서 할 단계가 남아 있던 탭이 끝났을 때만 카드가 뜹니다.

- Dungeon tab levels are now the last boss's level minus 3 (Dalaran 30, The Drowned City 37, Razorfen Downs 38, Krol'dok 42, Wailing Caverns 19, Shadowfang Keep 23, Blackfathom Deeps 25, Excavation Site 28, Scarlet Monastery 32 / 39, Uldaman 44, Sunken Temple 52, Stratholme 59).
- Fixed: the "tab done" card popped up for an old tab finished long ago (when leaving a dungeon redrew the tabs). It now comes only for a tab that had steps left this session.

## 1.0.21
- 작성자 표시를 커스포지 닉네임 AGI1로 바꿨습니다 (팩 정보, 라이선스, 설정 애드온). 가이드 내용은 바뀌지 않았습니다.

- The author is shown as AGI1, the CurseForge name (pack info, licence, setup addon). No guide changes.

## 1.0.20
- 레벨업은 Polestar 기본 가이드로, 던전은 Nood 던전 탭으로 하는 방식으로 바꿨습니다 (Polestar 시뮬레이터로 비교했을 때 기본 가이드의 레벨업이 더 빨랐습니다). Nood 레벨업 가이드는 그대로 남아 있어 원하면 골라 쓸 수 있습니다.
  - Nood가 더 이상 "가이드 추천"을 Nood 가이드로 고정하지 않습니다. 업데이트 후 처음 접속하면 Nood를 깔기 전의 값으로 한 번 되돌립니다.
  - "회색 퀘스트 건너뛰기"를 켭니다. 던전으로 레벨이 앞서가면 기본 가이드가 회색이 된 낮은 퀘스트를 알아서 뺍니다.
- 던전 탭이 선행 퀘스트를 받을 수 있는 레벨에 먼저 열립니다: 붉은십자군 수도원 28, 달라란 30, 가라앉은 도시 32, 울다만 37, 줄파락 43, 아탈학카르 신전 47, 스트라솔름 55. 선행 퀘스트를 마치면 탭이 "N레벨 도달" 단계에서 기다리고, 그동안 레벨업 탭으로 돌아가 렙업합니다. 던전 레벨이 되면 "던전 갈 레벨이 되었습니다" 카드의 [탭으로 가기]로 돌아옵니다. 선행이 동선에서 먼 던전(가시덩굴 구릉, 마라우돈, 발굴 현장 등)은 지금처럼 던전 레벨에 열고 던전 퀘스트와 같이 받습니다.
- 던전 탭을 다 마치면 "던전 탭을 마쳤습니다" 카드가 뜨고 [탭 닫기]로 닫을 수 있습니다.
- 고침: 던전에 들어가면 던전 퀘스트가 남았는데도 던전 탭이 "가이드 완료"로 끝나던 문제. 던전 탭을 Polestar의 던전 가이드 종류로 바꿔, 단계를 다 해야만 끝납니다 (경험치가 줄어든 퀘스트를 빼는 레벨업 가이드 규칙도 던전 탭에는 적용되지 않습니다).
- 던전 탭은 Polestar 언어 설정이 한국어면 한국어 탭("던전: …")으로 엽니다.

- Level with Polestar's own guides and run dungeons in Nood's dungeon tabs (Polestar's route simulator found its leveling faster). Nood's leveling guides stay in the pack.
  - Nood no longer makes Polestar suggest its leveling guides; after the update the value from before Nood comes back once. "Skip grey quests" is turned on.
- Dungeon tabs open at the level their prerequisites can be done (Scarlet Monastery 28, Dalaran 30, The Drowned City 32, Uldaman 37, Zul'Farrak 43, Sunken Temple 47, Stratholme 55), wait at "reach level N" after them, and a card brings you back at the dungeon's level. A card offers to close a tab once it is done.
- Fixed: a dungeon tab ended ("guide complete") on entering the dungeon with its quests still open. The tabs are Polestar dungeon guides now and end only when their steps are done.

## 1.0.19
- 다음 단계 목록: 이미 해 둔 단계는 "✓ 이미 완료"로 흐리게, 일부만 한 단계는 "✓ 2/3"처럼 몇 개 했는지 보여 줍니다. 표시만 바꾸며, 미리 한 단계는 예전처럼 도착하면 넘어갑니다.
  - Polestar의 "레이아웃" 기능(Nood 가이드 레이아웃)을 씁니다. Polestar 기본 레이아웃을 쓰고 있으면 처음 한 번 자동으로 바뀌고, 다른 레이아웃을 골라 두었으면 그대로 둡니다. 창 모양과 색(스킨)은 바뀌지 않습니다. 되돌리기: /nood undo

- Up next: steps you have already done show "already done" and are dimmed; partly done steps show how much. Display only (a Polestar layout, "Nood Guide", chosen once over Polestar's own layout; /nood undo goes back).

## 1.0.18
- 힐스브래드 던가록 정예 퀘스트 3종(힐스브래드 전투 6편, 험버트의 검, 언더시티 보고)을 뺐습니다. 정예(28~32레벨)에 비해 경험치가 적고 파티 구하기가 어렵기 때문입니다. 아라시 고원 뒤에는 타렌 밀을 거치지 않고 해머폴에서 바로 언더시티로 날아가 가시덤불 골짜기 비행선을 탑니다.

- The Dun Garok elite trio in Hillsbrad (Battle of Hillsbrad part 6, Humbert's Sword, the Undercity report) is left out: elites for little XP and hard to find a group. After Arathi you fly from Hammerfall straight to Undercity for the Stranglethorn zeppelin.

## 1.0.17
- 30-40 붉은십자군 수도원(묘지·도서관) 뒤: 지식의 시험은 수도원 바로 옆 언더시티(파퀄 핀탈라스)에서 제출합니다. 도서관 안에서 지식의 시험 책도 안내합니다.
- 오크·트롤·타우렌: 이어서 칼림도어로 — 썬더 블러프에서 타락의 개요 보고 → 소금 평원 신기루 경주장 퀘스트(로켓 자동차 부품, 소금 평원의 독, 단단한 등껍질, Load Lightening, A Bump in the Road, 네싱워리 상자) → 가젯잔 비행 지점 → 오그리마 → 언더시티 → 타렌 밀. 30~33레벨 퀘스트라 34 무렵이 경험치를 온전히 받는 마지막 때입니다. 네싱워리 상자는 가시덤불 골짜기 네싱워리 야영지에서 제출합니다.
- 수도원 탭 제출 순서: 언더시티 → 썬더 블러프 → 타렌 밀. 타락의 개요는 40-50 대신 이때 보고합니다.

- 30-40 after the Scarlet Monastery (Graveyard and Library): the Test of Lore is handed in in Undercity (Parqual Fintallas), next to the Monastery; the Library run now points to its book.
- Orc, Troll and Tauren then go to Kalimdor: the Compendium at Thunder Bluff -> the Mirage Raceway quests on the Shimmering Flats (Rocket Car Parts, Salt Flat Venom, Hardened Shells, Load Lightening, A Bump in the Road, Nesingwary's crate) -> the Gadgetzan flight path -> Orgrimmar -> Undercity -> Tarren Mill. The quests are 30-33, so about 34 is the last time they give full XP. Nesingwary's crate goes to his camp in Stranglethorn.
- Monastery tab hand-ins: Undercity -> Thunder Bluff -> Tarren Mill. The Compendium is handed in now instead of at 40-50.

## 1.0.16
- 30-40 가시덤불 골짜기(호드): 그롬골 도착 후 무법항 퀘스트(민물 악어 가죽·노래하는 수정 조각·붉은머리부족의 귀·적대적 탈취·야영지 조사)를 먼저 받아, 네싱워리 사냥(새끼 호랑이 등)과 같은 동선에서 함께 합니다. 포에버 신규 지믹스 연퀘(돈 될 만한 물건·열쇠는 어디에?·지믹스의 대탈출)도 함께 하고, 무법항에서 한 번에 제출한 뒤 배로 톱니항 → 오그리마로 갑니다. 두 번째 방문 때 무법항을 다시 왕복하지 않습니다.
- 30-40 던전 탭: 달라란·가라앉은 도시 퀘스트와 선행 퀘스트는 던전 탭에서만 안내합니다. 레벨업 가이드는 "던전 탭에서 안내합니다" 한 줄만 보여 줍니다.
- 던전·지역 카드 레벨: 가라앉은 도시 38, 크롤독 요새 43, 울다만 43, 강물터 42~44 (가시덤불 골짜기 도중이 아니라 스토나드 이후에 뜹니다).
- 포에버 신규 퀘스트 추가: 아라시 고원 Silky Sutures(해머폴), 먼지진흙 소택지 고블린 마을 3종(용의 늪 새끼용·비늘·용꼬리, 각 3,750 경험치), 운고로 Uncanny Crystal(토르와, 5,650 경험치).
- 40-60 던전 탭: 줄파락(가젯잔)·스트라솔름(동부 역병지대) 퀘스트 수락은 던전 탭에서 안내합니다. 탭 카드가 뜨기 전에 지나가는 곳(황야의 땅 울다만 퀘, 오그리마 마라우돈 퀘, 먼지진흙 소택지 티아라, 타나리스·동부 내륙 아탈학카르 신전 퀘, 검은바위 나락 2차 퀘)은 되돌아오지 않게 레벨업 가이드에 그대로 둡니다.
- 포에버 신규 퀘스트 추가 (40-60 동선 위): 잊혀진 땅 Carved Centaur Totems(칸 데즈헤파와 함께), 아즈샤라 Long Walks on the Beach·Blue Gold·Seals of the Sin'dorei·The Legashi Threat, 악령의 숲 A Sampling of Putrescence(은빛 심장과 같은 곰·늑대)·Stag Lord's Bauble.
- Polestar 최신 데이터로 다시 만들었습니다 (목표 표시가 일부 더 자세해짐).

- 30-40 Stranglethorn (Horde): the Booty Bay quests are taken right after Grom'gol and worked with the Nesingwary hunts; Forever's Zimmix chain too; one Booty Bay turn-in run, then the boat to Ratchet. No second Booty Bay round trip.
- 30-40 dungeon tabs: the Dalaran and Drowned City quests and their prerequisites are only in their tabs; the leveling guide says so in one line.
- Card levels: Drowned City 38, Krol'dok 43, Uldaman 43, Riverglades 42-44.
- New Forever quests: Silky Sutures (Arathi), the Mudsprocket three (Dustwallow), Uncanny Crystal (Un'Goro).
- 40-60 dungeon tabs: Zul'Farrak and Stratholme pick-ups are in their tabs; the ones the route passes before a tab's card stay in the leveling guide.
- More Forever quests: Carved Centaur Totems (Desolace), four in Azshara, two in Felwood.
- Rebuilt on Polestar's latest data.

## 1.0.15
- 달라란을 30-40 힐스브래드 재방문(붉은십자군 수도원 뒤)으로 옮겼습니다. 달라란 퀘스트는 30레벨부터 받을 수 있는데 힐스브래드만으로는 30이 안 되기 때문입니다.
  - 언더시티에서 Source of Power, 타렌 밀에서 감옥 습격·도시의 열쇠 수락 → 알터랙(비밀결사·돌 증표와 함께 열쇠·혈석) → 타렌 밀 제출 → 달라란 순찰 → 거리의 피 → 로더미어 호수 → 던전 → 제출.
  - 달라란 탭 카드는 33레벨에 뜹니다. 던전 탭 번호는 그대로라 열어 둔 탭과 기록이 유지됩니다.
- 30-40 시작: 썬더 블러프(복수의 운명·무쇠이빨 수락) → 멀고어 하늘감시자 고원 대지 고리회 퀘스트 3개(포에버 신규, 무리어미는 파티 선택) → 버섯구름 봉우리 → 톱니항 → 가시덩굴 우리 → 썬더 블러프 제출. 30~31레벨로 가시덩굴 우리에 들어갑니다.
- 복수의 운명은 레벨업 가이드에서도 썬더 블러프에서 받습니다 (탭 카드가 뜨기 전에 지나가도 놓치지 않게).

- Dalaran moved to the 30-40 Hillsbrad visit (after the Scarlet Monastery): its quests need level 30 and Hillsbrad alone ends short of it.
  - Source of Power in Undercity, Prison Break In and Key to the City in Tarren Mill -> Alterac (the key and the bloodstones with the Syndicate and the stone tokens) -> Tarren Mill turn-ins -> Dalaran Patrols -> Blood in the Streets -> Lordamere Lake -> the dungeon -> turn-ins.
  - The Dalaran card comes at 33. Dungeon tab numbers stay the same, so tabs you opened and your choices are kept.
- 30-40 start: Thunder Bluff (A Vengeful Fate, Steelsnap) -> the Earthen Ring's three quests on Skywatcher Plateau in Mulgore (Forever new; the Broodmother is optional, for a group) -> Thousand Needles -> Ratchet -> Razorfen Kraul -> Thunder Bluff turn-ins. You reach the Kraul at 30-31.
- A Vengeful Fate is also taken in Thunder Bluff in the leveling guide, so you don't miss it before the tab card shows.

## 1.0.14
- 지역 탭 카드: 강물터(41~43), 셴드랄라스(46~47), 하이잘 산(56~58) 레벨이 되면 던전 탭처럼 카드가 뜨고, Polestar의 해당 지역 가이드를 새 탭으로 엽니다. "이 지역은 안 함"으로 끌 수 있고 /nood 던전 으로 다시 띄웁니다.
- 카드는 가장 최근에 도달한 레벨의 것이 먼저 뜹니다 (41레벨이면 가라앉은 도시보다 강물터가 먼저).
- 검은바위 나락을 두 번 들어가는 동선으로 다시 짰습니다.
  - 1차 전: 토륨 거점 → 채석장 파이론 → 불꽃마루(유카·맥스워트) → 카르가스(3906 제출, 3907·3981·7201 수락) → 토륨 거점에서 입장.
  - 1차: 4081 처치, 고르샥 연계, 인센디우스, 마지막 정령, 리블리. 산의 심장은 선택.
  - 1차 뒤: 불꽃마루·카르가스 제출, 2차용 4082 수락.
  - 2차: 스랄 연계(4002·4003), 4082, 황제(4003→4004), 마무리 제출.
- 검은바위 첨탑 탭에 있던 맥스워트·유카 줄은 나락 1차 준비로 옮겼습니다.

- Zone tab cards: at the levels for the Riverglades (41-43), Shen'dralas (46-47) and Mount Hyjal (56-58) a card offers Polestar's guide for that zone in a new tab, like the dungeon tabs. "Skip this zone" turns it off; /nood dungeon shows it again.
- The card for the level you reached most recently comes first (at 41 the Riverglades before The Drowned City).
- Blackrock Depths is now planned as two runs.
  - Before run 1: Thorium Point -> Pyron at the quarry -> Flame Crest (Yuka, Maxwort) -> Kargath (turn in 3906, take 3907, 3981, 7201) -> enter from Thorium Point.
  - Run 1: the 4081 kills, the Gor'shak chain, Incendius, the Last Element, Ribbly. Heart of the Mountain is optional.
  - After run 1: turn-ins at Flame Crest and Kargath, take 4082 for run 2.
  - Run 2: the Thrall chain (4002, 4003), 4082, the Emperor (4003 -> 4004), final turn-ins.
- The Maxwort and Yuka lines moved from the Blackrock Spire tab to the run 1 prep.

## 1.0.13
- 버섯구름 봉우리를 25-30에서 30-40 시작(가시덩굴 우리 제출 뒤)으로 옮겼습니다. 25-30은 힐스브래드 → 달라란(30레벨)으로 바로 이어집니다.
- 버섯구름 봉우리는 한 번에: 무쇠이빨·초전도 장치 → 높새바람 봉우리(보급품, 비명소리, 집으로) → 믿음·인내·힘의 시험 → 지식의 시험 수락 → 썬더 블러프 제출. 붉은십자군 수도원 탭 때문에 다시 갈 필요가 없습니다.
- 연계가 남은 퀘스트는 레벨이 높아도 건너뛰지 않습니다(믿음의 시험 등, 가이드가 추가한 줄 포함).

- Thousand Needles moves from 25-30 to the start of 30-40 (after the Razorfen Kraul turn-ins). 25-30 now goes straight from Hillsbrad to Dalaran (level 30).
- Thousand Needles in one visit: Steelsnap and the Hypercapacitor Gizmo, Freewind Post quests, then the Tests of Faith, Endurance and Strength and the Test of Lore pick-up; no extra trip for the Scarlet Monastery tab.
- Chain quests are kept even when outlevelled (Test of Faith and others, also lines the guide adds).

## 1.0.12
- 동선 전체를 게임 데이터(퀘스트티 포에버) 기준으로 다시 맞췄습니다. 받을 수 없는 퀘스트를 받으라고 하던 곳, 선행 퀘스트가 빠진 곳을 고쳤습니다.
- 레벨이 높아 건너뛰던 퀘스트 중 뒤에 이어지는 퀘스트가 있는 것은 연계가 끝날 때까지 건너뛰지 않습니다 (중간에 연계가 끊기지 않게).
- 언데드·오크·트롤: 썬더 블러프 가는 길에 크로스로드 비행 지점·귀환석, 타우라조 비행 지점을 챙깁니다. 비행 지점이 없을 수 있는 비행 단계에는 "없으면 달려가세요"를 표시합니다.
- 던전 탭: 입구 인식을 고쳤고(다른 동굴·광산을 입구로 착각하지 않음), 탭에서 받는 퀘스트의 선행 사슬을 모두 넣었습니다. 레벨업 가이드에서 이미 한 것은 자동으로 넘어갑니다.
- 달라란: 달라란 순찰을 던전 전에 하고 던전에는 한 번만 들어갑니다.
- 가라앉은 도시: 썩은내 산호초 → 구루바시의 옛 전설(줄쿤다 폐허의 책) → 잃어버린 도시 찾기 순서로 하고, 던전 퀘스트는 그롬골에서 받은 뒤 들어갑니다.
- 붉은십자군 수도원: 33레벨에 "붉은십자군 수도원으로"를 받도록, 지식의 시험 책은 도서관 안에서 찾도록 했습니다.
- 검은바위 첨탑 안내는 57레벨부터 (주요 퀘스트가 57레벨부터).
- 그 밖에: 듀로타 사제 "약화의 주술" 퀘스트 번호, 흑마법사 공허 퀘스트(오크 전용), 제프라스 10레벨 직업 퀘스트 전 대기, 토그룬·달라란 순찰 위치, 다음 판용·받을 수 없는 퀘스트 정리, 퀘스트 목록 20개 초과 방지.

- The whole route now follows the game data (Questie Forever): fixed steps that asked for quests you could not take yet and missing prerequisites.
- Outlevelled quests that lead to later quests are no longer skipped until the chain is done, so chains don't break halfway.
- Undead/Orc/Troll pick up the Crossroads and Camp Taurajo flight paths and the Crossroads hearth on the way to Thunder Bluff; flights you may not have yet say "no flight path yet? run there".
- Dungeon tabs: better entrance detection (no more mines or caves taken for the dungeon) and full prerequisite chains; what the leveling guide already did passes by itself.
- City of Dalaran: Dalaran Patrols before the run, so you go in only once.
- The Drowned City: The Vile Reef -> The Gurubashi Legends of Old (the book at the Ruins of Zul'Kunda) -> Locating the Lost City; its quests are picked up in Grom'gol before going in.
- Scarlet Monastery: Into The Scarlet Monastery at level 33; the Test of Lore book is found in the Library.
- Lower Blackrock Spire is offered from level 57 (its main quests need 57).
- Also: Durotar Hex of Weakness quest id, the voidwalker quests for Orc warlocks only, waiting for level 10 before the Zephras class quests, Boss Tho'grun and Dalaran Patrols spots, quests you can't finish or take removed, the quest log kept under 20.

## 1.0.11
- 던전 탭에 바깥 퀘스트가 잘못 들어가던 문제를 고쳤습니다 (저습지 발굴 현장 탭의 타락한 정령·워시트 포우니·도둑맞은 보급품·귀향 등). 이 퀘스트들은 레벨업 가이드의 원래 자리로 돌아갔습니다.
- 붉은십자군 수도원 무기고·대성당(38-39레벨)을 별도 던전 탭으로 나눴습니다 (던전 탭 21개).

- Fixed dungeon tabs that took in quests done outside the dungeon (the Excavation Site: Wetlands tab had The Befouled Element, Washte Pawne, Stolen Freewind Supplies, Homeward Bound and more). They are back in the leveling guide where they belong.
- Scarlet Monastery Armory and Cathedral (levels 38-39) got a dungeon tab of their own (21 tabs).

## 1.0.10
- 던전 탭 안내를 게임 기본 대화창 대신 Polestar 알림 카드로 띄웁니다. 게임패드로 창을 닫을 때 나던 오류(ADDON_ACTION_FORBIDDEN, SetPreferredGamepadInteractTarget)를 고쳤습니다.

- The dungeon tab offer is now a Polestar heads-up card instead of a game dialog. Fixes the error when closing it with a gamepad (ADDON_ACTION_FORBIDDEN, SetPreferredGamepadInteractTarget).

## 1.0.9
- 던전 탭이 열자마자 "가이드 완료"로 끝나던 문제를 고쳤습니다 (가라앉은 도시 등). 던전 안에서 받는 퀘스트는 받을 때까지 탭이 기다립니다.
- 던전 탭에 입구까지 가는 이동 단계가 더 들어갑니다.

- Fixed dungeon tabs that finished the moment they opened (The Drowned City and others): quests given inside the dungeon now wait until you pick them up.
- More dungeon tabs start with the way to the entrance.

## 1.0.8
- 던전마다 별도 가이드를 만들었습니다 (20개). 던전 레벨이 되면 "던전 탭을 열까요?" 창이 뜨고, [탭 열기]를 누르면 새 탭에서 선행 퀘스트 → 던전 퀘스트 수락 → 입구 → 던전 → 제출을 안내합니다. 레벨업 가이드는 원래 탭에서 일반 퀘스트로 그대로 이어집니다.
- 붉은십자군 수도원 탭에 인내의 시험부터 이어지는 지식의 시험 사슬을 넣었습니다.
- 25-30: 썬더 블러프에서 무쇠이빨을 받고, 거대 승강기 아래에서 초전도 장치와 무쇠이빨을 한 뒤 높새바람 봉우리로 갑니다.
- Polestar 자체 던전 알림은 끄고 Nood 던전 탭 안내를 씁니다. 다시 묻기: /nood 던전

- Every dungeon now has its own guide (20). At a dungeon's level a window asks "Open its dungeon tab?"; Open the tab starts a new tab: the quests before it, picking up its quests, the way in, the run and the hand-ins. Your leveling guide goes on with zone quests in its own tab.
- The Scarlet Monastery tab includes the Test of Endurance -> Test of Lore chain.
- 25-30: pick up Steelsnap in Thunder Bluff; below the Great Lift do the Hypercapacitor Gizmo and Steelsnap before Freewind Post.
- Polestar's own dungeon heads-up is turned off in favour of Nood's dungeon tab offer. Ask again: /nood dungeon

## 1.0.7
- 25-60 던전도 Polestar 던전 탭으로 진행합니다 (발굴 현장: 저습지, 달라란, 가시덩굴 우리, 붉은십자군 수도원, 울다만, 줄파락, 마라우돈, 아탈학카르 신전, 검은바위 나락, 검은바위 첨탑, 스트라솔름).
- 던전 차례가 되면 Polestar 던전 카드가 저절로 뜹니다. 명령어 없이 "퀘스트 수집"만 누르면 됩니다.
- 던전 퀘스트의 제출 단계는 퀘스트를 완료했을 때만 나옵니다 (던전 탭에서 이미 냈거나 던전을 건너뛰면 저절로 지나갑니다).
- 던전 안에서만 받는 퀘스트의 단계는 본 가이드에서 뺐습니다 (던전 탭이 안내합니다).

- The 25-60 dungeons also run in Polestar's dungeon tabs.
- At a dungeon step the Polestar dungeon card opens by itself: just press "Pick up the quests", no command needed.
- A dungeon quest's hand-in step shows only once the quest is done (handed in from the tab, or the dungeon skipped: it passes by itself).
- Steps of quests picked up only inside a dungeon left the main guide (the dungeon tab has them).

## 1.0.6
- 가이드를 단순하게 바꿨습니다: 한 단계에 할 일 한 줄. 하면 그 줄이 사라지고 다음 단계로 넘어갑니다. 되풀이 설명·구간 제목·참고 메모 줄을 없애고, 꼭 필요한 안내만 목표 밑에 짧게 남겼습니다.
- 퀘스트를 포기하면 가이드가 그 퀘스트와 이어지는 단계를 바로 건너뜁니다 (Polestar 옵션 "가이드 퀘스트를 포기했을 때 → 항상 건너뛰기"를 자동 설정, /nood undo 로 되돌리기).
- 12-25 던전은 Polestar 던전 탭으로 진행합니다: 던전 알림 카드에서 "퀘스트 수집"을 누르면 새 탭에 수집·던전·제출 안내가 열립니다.
- Polestar 자동 플레이 시험에서 막히던 퀘스트 12건을 고쳤습니다.
- Polestar 0.4.2 이상이 필요합니다.

- The guide is simpler: one line per step; do it and the line goes, the next step follows. Restated descriptions, section headers and side notes are gone; only the short tips that matter stay under the goal.
- Abandon a quest and the guide skips it and what follows at once (sets Polestar's "When you abandon a guide quest" to "Always skip it"; /nood undo to revert).
- The 12-25 dungeons run in Polestar's dungeon tabs: press "Pick up the quests" on the dungeon card and a new tab guides the pickup, the run and the hand-ins.
- Fixed 12 quests where Polestar's playtest got stuck.
- Needs Polestar 0.4.2 or later.

## 1.0.5
- 단계 맨 위 설명에도 체크박스를 달았습니다. 몹 처치·퀘템 루팅처럼 오래 걸리는 단계에서도 한 번 읽고 체크하면 접혀서 사라집니다.
- 귀환석을 쓰기 몇 단계 전에 "[알림]" 줄로 미리 알려 줍니다 (귀환석을 아껴 두고 재사용 대기시간 확인).

- The description at the top of each step now has a checkbox too: tick it once read and it folds away, even in long kill or loot steps.
- A "[Heads-up]" line a few steps before each Hearthstone step tells you to keep the stone (and check its cooldown).

## 1.0.4
- 첫 정식(Release) 배포입니다. 내용은 1.0.4-beta 와 같습니다.
- 지금까지 베타로 올린 내용(1.0.0~1.0.4-beta)이 모두 들어 있습니다: 호드 1-60 던전 중심 레벨업, 한국어·영어 팩, "퀘스트 레벨+4" 자동 건너뛰기, 1-12 퀘스트 순서 보정, 12레벨 대기 단계, 근처에서 할 일용 목표 분리, 메모 체크박스.

- First full (Release) version; the same content as 1.0.4-beta.
- Everything from the betas (1.0.0 to 1.0.4-beta): dungeon-focused Horde leveling 1-60, Korean and English packs, the "quest level + 4" auto-skip, the 1-12 prerequisite order, the level-12 step, objectives split for Dynamic Questing, and checkboxes on the notes.

## 1.0.4-beta
- 가이드의 설명·선택 메모(ⓘ 줄)에 체크박스를 달았습니다. 체크하면 완료로 접혀 화면이 정리되고, 체크하지 않아도 가이드는 그대로 넘어갑니다.

- The guide's notes (the ⓘ lines) now have a checkbox: tick one and it folds away with the done goals; unticked, they never hold the step.

## 1.0.3-beta
- 1-12 가이드가 11레벨에서 끝나 버리던 문제 수정: 가이드 끝에 "12레벨 달성" 단계를 넣어, 12레벨이 되면 12-25 Nood 로 이어집니다.
- Polestar "근처에서 할 일"(Dynamic Questing)이 더 많이 뜨도록, 퀘스트 목표를 처치·수집·상호작용별로 나눴습니다 (발컨 사냥터 위치는 그대로). 던전·정예 퀘스트는 그대로 둡니다.
- 12레벨 안내 문구와 제프라스 마지막 안내의 가이드 이름(12-25 Nood)을 정리했습니다.

- The 1-12 guides no longer end at level 11: a final "reach level 12" step holds them, then 12-25 Nood follows.
- Quest goals are split into kill/collect/interact objectives where nothing is lost, so Polestar's Dynamic Questing ("While you're here") offers them when you pass by (BalCon's hunting spots kept; dungeon and elite quests stay whole).
- Tidied the level-12 note and the guide name at the end of Zephras (12-25 Nood).

## 1.0.2-beta
- 발컨 가이드 1.2.3 의 수정 사항을 반영했습니다.
- 멀고어 1-12: 사냥터 위치 보정 (검독수리, 썬더혼 토템상, 와일드메인 토템상, 사냥꾼의 길, 사냥꾼 길들이기 2종).
- 제프라스: 현상 수배 게시판(벌가라) 위치 보정.
- 12-25 "빛나는 조각": 톱니항 스퍼터밸브와 대화하는 단계를 추가하고, 팔라 세이지윈드 보고는 톱니항을 다녀온 뒤로 옮겼습니다.

- Brings in the fixes from the BalCon guide 1.2.3.
- Mulgore 1-12: corrected hunting spots (Swoop Hunting, Thunderhorn Totem, Wildmane Totem, The Hunter's Way, two Taming the Beast quests).
- Zephras: corrected the wanted poster (Vulgara) location.
- 12-25 "The Glowing Shard": added the talk with Sputtervalve in Ratchet; the turn-in to Falla Sagewind now comes after Ratchet.

## 1.0.1-beta
- 1-12 가이드(듀로타·멀고어·티리스팔·제프라스)의 퀘스트 순서를 게임의 선행 퀘스트 관계에 맞췄습니다. 선행 퀘스트를 끝내기 전에 받게 되어 있던 퀘스트를 선행 완료 뒤로 옮겼습니다.
- 제프라스(스카이본): 메인 줄거리 순서를 바로잡았습니다. 사냥꾼 야수 길들이기는 하나씩 받아 완료합니다. "Standing Our Ground" 를 추가했습니다.
- 티리스팔: 성기사에게 "얼빠진 좀비" 퀘스트를 추가했습니다 (성기사 퀘스트의 선행). 수락 레벨이 필요한 곳에 사냥 단계를 넣었습니다.
- "크로스로드로의 여정"은 스카이본 전용이라 오크·트롤·언데드 단계에서 뺐습니다.
- 25-30, 50-60 의 일부 퀘스트도 같은 방식으로 순서를 맞췄습니다.

- The 1-12 guides (Durotar, Mulgore, Tirisfal, Zephras) now follow the game's prerequisite order: a quest that was taken before its prerequisite was handed in moves to after that hand-in.
- Zephras (Skyborne): the main storyline is in order. Hunter taming quests are taken and handed in one at a time. Added "Standing Our Ground".
- Tirisfal: paladins get "The Mindless Ones" (needed for the paladin quests). Grind steps where a quest needs a level.
- "Journey to the Crossroads" is Skyborne-only, so it is no longer shown to Orcs, Trolls and Undead.
- A few quests in 25-30 and 50-60 are reordered the same way.

## 1.0.0-beta
- 첫 공개 (베타). 호드 1-60 던전 중심 레벨업: 시작 지역 4종(1-12) → 12-25 → 25-30 → 30-40 → 40-50 → 50-60.
- 한국어 팩(Nood 가이드)과 영어 팩(Nood Guide)이 함께 들어 있습니다. 가이드 메뉴에서 쓰는 언어 쪽을 고르세요.
- "퀘스트 레벨 + 4" 이상이면 그 퀘스트 단계를 자동으로 건너뜁니다 (발컨 가이드와 같은 규칙).
- 처음 접속할 때 Polestar 옵션 몇 가지를 가이드에 맞춥니다. 되돌리기: `/nood undo`
- 발컨(BalCon) Guidelime 가이드 1.2.2 를 참고해 만들었고, Polestar 공식 컴파일러로 빌드했습니다.

- First public release (beta). Dungeon-focused Horde leveling 1-60: four starting zones (1-12), then 12-25, 25-30, 30-40, 40-50, 50-60.
- Ships a Korean pack and an English pack; pick your language in the guide menu.
- Quest steps are left out once you are at "quest level + 4" or higher (the BalCon guide's rule).
- Sets a few Polestar options on first login. Undo: `/nood undo`
- Based on the BalCon Guidelime guide 1.2.2; built with Polestar's own compiler.
