-- 지역 이동 전 알림 목록 (ZonePrep.lua가 읽음). 호드, Polestar 기본 가이드 기준.
-- 빼고 싶은 줄은 맨 앞에 "--"를 붙이거나 줄을 지우면 됩니다. 다른 줄에는 영향이 없습니다.
-- What to take or buy before moving to the next zone (read by ZonePrep.lua): Horde, Polestar's own leveling guides.
-- To drop a row, comment it out or delete it; no other row depends on it.
--
-- guides: 이 가이드를 하는 동안에만 알림. Polestar 가이드 id에서 "forever/", "horde/"와 순서 번호를 뺀 이름
--         (forever/horde/30-40/06-badlands → "30-40/badlands"), so a renumbered guide still matches.
-- map: uiMapID. x, y: 0-100.  r: 야외 NPC는 이 거리(지도 좌표) 안에서만 알림, 없으면 그 도시 전체 (no r: the whole city)
-- min: 받을 수 있는 레벨  lv: 퀘스트 레벨  xp: 경험치(와우헤드 포에버)
-- pre: 먼저 완료해야 하는 퀘스트  not_: 이 중 하나를 받았거나 완료했으면 알리지 않음 (one of these taken or done: no card)

NoodGuidePrep = {
	quests = {
		{ id = 2842, ko = "선임기술자 스쿠티", en = "Chief Engineer Scooty", min = 20, lv = 35, xp = 275,
			guides = { "30-40/thousand-needles", "30-40/stranglethorn-vale" },
			map = 1454, x = 75.5, y = 25.4, npcKo = "소빅", npcEn = "Sovik",
			toKo = "가시덤불 골짜기", toEn = "Stranglethorn Vale", whereKo = "무법항의 스쿠티에게", whereEn = "to Scooty in Booty Bay" },
		{ id = 94895, ko = "잃어버린 화물 상자", en = "Lost Shipping Crate", min = 36, lv = 38, xp = 285, not_ = { 93443, 94841, 94930 },
			guides = { "30-40/dustwallow-marsh" },
			map = 1443, x = 23.4, y = 72.6, r = 8, npcKo = "바닥의 화물 상자", npcEn = "the crate on the ground",
			toKo = "강물터", toEn = "Riverglades", whereKo = "파우더퓨즈 항구에서 완료", whereEn = "hand in at Powderfuse Port" },
		{ id = 95143, ko = "탄자니를 찾아서", en = "Finding Tan'jani", min = 36, lv = 38, xp = 285,
			guides = { "30-40/arathi-highlands" },
			map = 1417, x = 74.6, y = 36.3, r = 8, npcKo = "토건", npcEn = "Tor'gan",
			toKo = "강물터", toEn = "Riverglades", whereKo = "로그마에서 완료", whereEn = "hand in at Rogma" },
		{ id = 97378, ko = "거울비늘", en = "Mirrorscale", min = 45, lv = 50, xp = 4700, pre = { 1205 },
			guides = { "40-50/azshara" },
			map = 1456, x = 61.2, y = 80.8, npcKo = "멜로르 스톤후프", npcEn = "Melor Stonehoof",
			toKo = "페랄라스", toEn = "Feralas", whereKo = "거울비늘 처치 후 썬더 블러프로 돌아와 완료", whereEn = "kill Mirrorscale, hand in back at Thunder Bluff" },
		{ id = 3504, ko = "배신", en = "Betrayed", min = 44, lv = 53, xp = 2650, not_ = { 3505 },
			guides = { "40-50/azshara", "50-60/un-goro-crater", "50-60/felwood" },
			map = 1454, x = 75.1, y = 34.2, npcKo = "벨그롬 록마울", npcEn = "Belgrom Rockmaul",
			toKo = "아즈샤라", toEn = "Azshara", whereKo = "아그토르에게", whereEn = "to Ag'tor Bloodfist" },
		{ id = 97000, ko = "기억의 결", en = "Grain of Memory", min = 54, lv = 57, xp = 3000,
			guides = { "50-60/azshara", "50-60/eastern-plaguelands" },
			map = 1458, x = 54.7, y = 38.3, npcKo = "아비게일 소우어", npcEn = "Abigail Sawyer",
			toKo = "하이잘 산", toEn = "Mount Hyjal", whereKo = "낡은 옷장(33, 41)에서 완료", whereEn = "hand in at the Old Wardrobe (33, 41)" },
		{ id = 5163, ko = "깜짝 기계설인 대작전", en = "Are We There, Yeti?", min = 52, lv = 58, xp = 7750, pre = { 977 },
			guides = { "50-60/eastern-plaguelands", "50-60/mount-hyjal", "50-60/felwood" },
			map = 1452, x = 60.9, y = 37.7, r = 8, npcKo = "우미 럼플스니커", npcEn = "Umi Rumplesnicker",
			toKo = "타나리스·운고로 분화구", toEn = "Tanaris and Un'Goro", whereKo = "기계설인을 보여 주고 눈망루 마을로 돌아와 완료", whereEn = "show the yeti around, hand in back at Everlook" },
		{ id = 97319, ko = "A Cousin Abroad", en = "A Cousin Abroad", min = 55, lv = 55, xp = 560, not_ = { 92842 },
			guides = { "50-60/azshara", "50-60/eastern-plaguelands" },
			map = 1420, x = 83.1, y = 68.6, r = 8, npcKo = "은빛장교 가루쉬", npcEn = "Argent Officer Garush",
			toKo = "하이잘 산", toEn = "Mount Hyjal", whereKo = "입구의 Thark Gorax에게", whereEn = "to Thark Gorax at the way in" },
		{ id = 91952, ko = "오염의 원인", en = "The Source of the Corruption", min = 55, lv = 55, xp = 560,
			guides = { "50-60/eastern-plaguelands" },
			map = 1448, x = 51.0, y = 82.2, r = 8, npcKo = "그레타 모스후프", npcEn = "Greta Mosshoof",
			toKo = "하이잘 산", toEn = "Mount Hyjal", whereKo = "Ketharas에게", whereEn = "to Ketharas" },
	},

	-- 경매장 묶음. at: { 가이드, 도시 } 그 가이드를 하면서 그 도시에 있을 때 알림. 경매장이 있는 곳만: 1454 오그리마,
	-- 1456 썬더 블러프, 1458 언더시티, 1446 타나리스(가젯잔 중립 경매장 근처에서만, ZonePrep.lua의 FIELD).
	-- items: { 아이템, 개수, 쓰는 퀘스트, 한글, 영문 }. 이미 완료한 퀘스트의 아이템과 가방·은행에 있는 만큼은 빼고 보여 줌.
	-- quest: 묶음의 마지막 퀘스트. 완료했으면 묶음 전체를 알리지 않음.
	auction = {
		{ id = "jarl", quest = 1203, ko = "자를의 검", en = "Jarl Needs a Blade", lv = 35, xp = 3450,
			toKo = "먼지진흙 습지대", toEn = "Dustwallow Marsh",
			at = { { "30-40/stranglethorn-vale", 1454 }, { "30-40/stranglethorn-vale", 1456 }, { "30-40/dustwallow-marsh", 1446 } },
			items = { { 3853, 1, 1203, "달의 강철 브로드소드", "Moonsteel Broadsword" } } },
		{ id = "pearls", quest = 705, ko = "진주잡이", en = "Pearl Diving", lv = 37, xp = 3550,
			toKo = "황야의 땅", toEn = "Badlands",
			at = { { "30-40/dustwallow-marsh", 1454 }, { "30-40/arathi-highlands", 1458 } },
			items = { { 4611, 9, 705, "푸른 진주", "Blue Pearl" } } },
		{ id = "lotwil", quest = 715, ko = "최고의 냉각제부터 액체 돌까지 3개", en = "Coolant Heads Prevail to Liquid Stone (3 quests)", lv = 37, xp = 7800,
			toKo = "황야의 땅", toEn = "Badlands",
			at = { { "30-40/dustwallow-marsh", 1454 }, { "30-40/arathi-highlands", 1458 } },
			items = {
				{ 3829, 1, 713, "냉기 오일", "Frost Oil" },
				{ 4389, 1, 714, "태엽장치", "Gyrochronatom" },
				{ 929, 1, 715, "치유 물약", "Healing Potion" },
				{ 3823, 1, 715, "하급 투명 물약", "Lesser Invisibility Potion" },
			} },
		{ id = "pages", quest = 338, ko = "가시덤불 골짜기의 푸른 언덕", en = "The Green Hills of Stranglethorn", lv = 40, xp = 7820,
			toKo = "가시덤불 골짜기", toEn = "Stranglethorn Vale",
			at = { { "30-40/dustwallow-marsh", 1454 }, { "30-40/arathi-highlands", 1458 } },
			pagesKo = "책장", pagesEn = "Pages", -- the items' names are page numbers: "책장 1, 4, 6"
			items = {
				{ 2725, 1, 339, "1", "1" }, { 2728, 1, 339, "4", "4" }, { 2730, 1, 339, "6", "6" }, { 2732, 1, 339, "8", "8" },
				{ 2734, 1, 340, "10", "10" }, { 2735, 1, 340, "11", "11" }, { 2738, 1, 340, "14", "14" }, { 2740, 1, 340, "16", "16" },
				{ 2742, 1, 341, "18", "18" }, { 2744, 1, 341, "20", "20" }, { 2745, 1, 341, "21", "21" }, { 2748, 1, 341, "24", "24" },
				{ 2749, 1, 342, "25", "25" }, { 2750, 1, 342, "26", "26" }, { 2751, 1, 342, "27", "27" },
			} },
		{ id = "silk", quest = 4449, ko = "화장실에 갇힌 사람", en = "Caught!", lv = 45, xp = 3900,
			toKo = "이글거리는 협곡", toEn = "Searing Gorge",
			at = { { "40-50/feralas", 1456 }, { "40-50/tanaris", 1446 } },
			items = { { 4306, 15, 4449, "비단 옷감", "Silk Cloth" } } },
		{ id = "ame", quest = 4244, ko = "에이미 01 추적", en = "Chasing A-Me 01", lv = 53, xp = 3950,
			toKo = "운고로 분화구", toEn = "Un'Goro Crater",
			at = { { "40-50/azshara", 1454 }, { "40-50/azshara", 1456 }, { "40-50/azshara", 1446 } },
			items = { { 10561, 1, 4244, "미스릴 형틀", "Mithril Casing" } } },
	},
}
