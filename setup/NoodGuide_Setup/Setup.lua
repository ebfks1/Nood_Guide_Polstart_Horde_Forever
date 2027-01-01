-- Nood Guide for Polestar (NoodGuide_Setup): sets a few Polestar options once, and offers each dungeon's Nood guide in
-- a Polestar tab beside the leveling guide (Polestar's own, or Nood's).
-- Nood 가이드: Polestar 옵션 몇 가지를 처음 한 번만 맞추고(새로 추가된 옵션은 업데이트 후 한 번), 던전마다 Nood 던전 가이드를
-- 레벨업 가이드(Polestar 기본 또는 Nood) 옆 새 탭으로 열어 줍니다.
--   /nood                       다시 적용 · apply again
--   /nood undo (되돌리기)        바꾸기 전 값으로 · back to the values from before
--   /nood 던전 (dungeon)         지금 레벨의 던전·지역 탭 안내 다시 · offer the dungeon / zone tab for your level again
--   /nood 알림 (prep)            지역 이동 전 알림 켜기/끄기 · "before you go" cards on / off (ZonePrep.lua)
local KO = GetLocale and GetLocale() == "koKR"
local TAG = "|cffffd200" .. "Nood" .. "|r: "

-- { Polestar setting, value, what it does }
local WANT = {
	{ "ui.instance", "show",
		"던전 안에서도 가이드 창을 보여 줍니다", "the guide window stays visible inside dungeons" },
	{ "ui.notesOpen", true,
		"단계 설명을 처음부터 전부 펼쳐 보여 줍니다", "step tips start opened in full" },
	{ "ui.upcoming", 3,
		"다음 단계 3개를 미리 보여 줍니다", "the next 3 steps are listed under the current one" },
	{ "ui.upcomingOpen", true,
		"다음 단계 목록을 펼친 채로 둡니다", "the list of next steps starts opened" },
	{ "behavior.closeSkipped", false,
		"가이드에 없는 퀘스트 창을 자동으로 닫지 않습니다", "quest windows the guide does not use are not closed for you" },
	{ "behavior.lostQuests", "skip",
		"퀘스트를 포기하면 가이드가 그 퀘스트와 이어지는 단계를 건너뜁니다", "abandoning a quest skips it and what follows in the guide" },
	{ "behavior.skipGrey", true,
		"회색이 된 낮은 레벨 퀘스트는 가이드가 건너뜁니다 (던전으로 레벨이 앞서갈 때)", "grey quests are skipped (when dungeons put you ahead of the route)" },
	{ "dungeons.headsUp", false,
		"Polestar 자체 던전 알림 대신 Nood 던전 탭 안내를 씁니다", "Nood's dungeon tab offer replaces Polestar's own dungeon heads-up" },
}

local function ready()
	return type(Polestar) == "table" and type(Polestar.Get) == "function" and type(Polestar.Set) == "function"
end

local function apply(again)
	if not ready() then return end
	NoodGuideDB = type(NoodGuideDB) == "table" and NoodGuideDB or {}
	local db = NoodGuideDB
	db.prev = type(db.prev) == "table" and db.prev or {}
	db.done = type(db.done) == "table" and db.done or {}
	if db.applied == 1 then -- set by 1.0.5 and before: those options are done already
		for _, path in ipairs({ "ui.instance", "ui.notesOpen", "ui.upcoming", "ui.upcomingOpen", "behavior.closeSkipped" }) do db.done[path] = true end
		db.applied = 2
	end
	-- 1.0.20: leveling goes with Polestar's own guides (Nood's dungeon tabs beside them), so Nood no longer makes
	-- Polestar suggest its leveling guides; the value from before Nood set it comes back once.
	if not db.suggestBack then
		db.suggestBack = true
		local was = db.prev["behavior.suggestFrom"]
		local ok, now = pcall(Polestar.Get, "behavior.suggestFrom")
		if was and ok and (now == "nood" or now == "nood-ko") then
			pcall(Polestar.Set, "behavior.suggestFrom", was.v)
			print(TAG .. (KO and "가이드 추천을 Polestar 기본으로 되돌렸습니다 (레벨업은 기본 가이드, 던전은 Nood 탭)."
				or "guide suggestions are Polestar's own again (level with its guides, run dungeons in Nood's tabs)."))
		end
		db.prev["behavior.suggestFrom"] = nil
	end
	local said = false
	for _, w in ipairs(WANT) do
		local path, value = w[1], w[2]
		if again or not db.done[path] then
		db.done[path] = true
		if not said then
			said = true
			print(TAG .. (KO and "Polestar 옵션을 Nood 가이드에 맞췄습니다 (되돌리기: /nood undo)" or "Polestar options set for Nood Guide (to undo: /nood undo)"))
		end
		local ok, now = pcall(Polestar.Get, path)
		if ok and now ~= value then
			if db.prev[path] == nil then db.prev[path] = { v = now } end
			pcall(Polestar.Set, path, value)
			print("  - " .. (KO and w[3] or w[4]))
		end
		end
	end
	db.applied = 2
end

local function undo()
	if not ready() then return end
	local db = type(NoodGuideDB) == "table" and NoodGuideDB or {}
	for path, old in pairs(type(db.prev) == "table" and db.prev or {}) do
		pcall(Polestar.Set, path, old.v)
	end
	db.prev = {}
	if NoodGuideUpNext then NoodGuideUpNext.Undo() end
	print(TAG .. (KO and "Polestar 옵션을 바꾸기 전 값으로 되돌렸습니다." or "Polestar options are back to their values from before."))
end


---------------------------------------------------------------------------
-- 던전 탭 (1.0.20): 레벨업은 Polestar 기본 가이드(또는 Nood 레벨업 가이드)로 하고, 던전은 Nood 탭으로.
--  1) 선행 퀘스트를 받을 수 있는 레벨(pre, 없으면 던전 레벨)에 "○○ 던전 탭을 열까요?" 카드 → [탭 열기]
--  2) 던전 레벨 전이면 탭은 선행 퀘스트 뒤 "N레벨 도달" 단계에서 기다림 → 레벨업 탭으로 돌아가 렙업
--  3) 던전 레벨이 되면 "던전 갈 레벨이 되었습니다" 카드 → [탭으로 가기]
--  4) 탭을 다 마치면 "던전 탭을 마쳤습니다" 카드 → [탭 닫기]
-- Dungeon tabs: offered at the prerequisites' level (pre) or the dungeon's; a card again at the dungeon's level
-- when the tab was opened before it; a card to close the tab once its guide is done. NoodGuideDungeons: Dungeons.lua.
---------------------------------------------------------------------------
local waiting = false
local soon -- offer again in a moment (below)

local function charDB()
	NoodGuideCharDB = type(NoodGuideCharDB) == "table" and NoodGuideCharDB or {}
	NoodGuideCharDB.dungeons = type(NoodGuideCharDB.dungeons) == "table" and NoodGuideCharDB.dungeons or {}
	return NoodGuideCharDB.dungeons
end

-- per character: slug -> level a "time to go" card was put off at ("Later")
local function goLaterDB()
	charDB()
	NoodGuideCharDB.goLater = type(NoodGuideCharDB.goLater) == "table" and NoodGuideCharDB.goLater or {}
	return NoodGuideCharDB.goLater
end

-- Korean when Polestar shows Korean: its Language setting (Polestar.Language), else the game's
local function korean()
	local Lg = type(Polestar) == "table" and Polestar.Language
	local ok, lang = false, nil
	if Lg and Lg.Get then ok, lang = pcall(Lg.Get) end
	if ok and type(lang) == "string" and lang ~= "game" then return lang == "koKR" end
	return KO
end

-- A zone row (d.zone) opens Polestar's own guide for that Forever zone (d.guide), written from players' recordings.
local function guideId(d) return d.guide or ((korean() and "nood-ko/" or "nood/") .. d.slug) end

-- the dungeon row of a Nood tab's guide id (either language), or nil
local function rowOf(id)
	if type(id) ~= "string" or type(NoodGuideDungeons) ~= "table" then return nil end
	local slug = id:match("^nood%-ko/(.+)$") or id:match("^nood/(.+)$")
	for _, d in ipairs(NoodGuideDungeons) do
		if (slug and d.slug == slug) or (d.guide and d.guide == id) then return d end
	end
	return nil
end

local function kindKo(d) return d.zone and "지역" or "던전" end

local function openTab(d)
	local E = ready() and Polestar.Engine
	local ok, idx = false, nil
	if E and E.OpenTab then ok, idx = pcall(E.OpenTab, guideId(d), true) end
	local lv = UnitLevel("player") or 0
	if ok and idx then
		local st = charDB()[d.slug]
		if type(st) ~= "string" or not st:match("^open") then charDB()[d.slug] = "open:" .. lv end
		if d.pre and lv < d.min then
			print(TAG .. (KO and ("%s 던전 탭을 열었습니다. 선행 퀘스트를 먼저 하고, 던전은 %d레벨이 되면 다시 알려 드립니다."):format(d.ko, d.min)
				or ("opened the %s tab. Do its prerequisites first; you'll be told again at level %d for the dungeon."):format(d.en, d.min)))
		else
			print(TAG .. (KO and (d.ko .. " " .. kindKo(d) .. " 탭을 열었습니다. 레벨업 가이드는 원래 탭에 그대로 있습니다.")
				or ("opened the " .. d.en .. " tab. Your leveling guide stays in its own tab.")))
		end
		return true
	end
	print(TAG .. (KO and "탭을 열지 못했습니다. Polestar 탭이 가득 찼다면(최대 6개) 하나를 닫고 /nood 던전 을 입력하세요."
		or "could not open the tab. If Polestar's tabs are full (6 at most), close one and type /nood dungeon."))
	return false
end

local function closeTab(d)
	local E = ready() and Polestar.Engine
	if not (E and E.GetTabs and E.CloseTab) then return end
	local ok, tabs = pcall(E.GetTabs)
	if not ok or type(tabs) ~= "table" then return end
	for i = #tabs, 1, -1 do
		if rowOf(tabs[i].guideId) == d then pcall(E.CloseTab, i) end
	end
end

local function startOf(d) return d.pre or d.min end

-- the tab to offer: a row reached (its prerequisites' level, or its own), not opened, skipped or finished
local function nextDungeon(force)
	if type(NoodGuideDungeons) ~= "table" then return nil end
	-- The newest row you have reached wins (a zone at 41 before a 35-40 dungeon still in its window);
	-- at the same level the dungeon row (listed first) wins.
	local lv, db, best = UnitLevel("player") or 1, charDB(), nil
	for _, d in ipairs(NoodGuideDungeons) do
		local st = db[d.slug]
		local later = type(st) == "string" and tonumber(st:match("^later:(%d+)"))
		local taken = type(st) == "string" and (st:match("^open") or st == "skip" or st == "done" or st == "go")
		if lv >= startOf(d) and lv <= d.max + 3 and not taken and (force or not later or later < lv) then
			if not best or startOf(d) > startOf(best) then best = d end
		end
	end
	return best
end

-- a tab opened before its dungeon's level, now at that level: "time to go"
local function goDungeon(force)
	if type(NoodGuideDungeons) ~= "table" then return nil end
	local lv, db, later = UnitLevel("player") or 1, charDB(), goLaterDB()
	for _, d in ipairs(NoodGuideDungeons) do
		local st = db[d.slug]
		local at = type(st) == "string" and tonumber(st:match("^open:(%d+)"))
		if at and at < d.min and lv >= d.min and lv <= d.max + 3 and (force or not later[d.slug] or later[d.slug] < lv) then
			return d
		end
	end
	return nil
end

-- The offer is a Polestar heads-up card (UI.ClassToast.ShowCard), the same card as its class-quest and dungeon
-- heads-ups. Not a StaticPopup: a dialog an addon defines taints the gamepad's dialog controls, and closing it
-- with a gamepad then makes the game block SetPreferredGamepadInteractTarget (ADDON_ACTION_FORBIDDEN).
local function hideCard()
	local CT = Polestar.UI and Polestar.UI.ClassToast
	if CT and CT.Hide then pcall(CT.Hide) end
end

-- One card at a time: answering it brings the next one due (Uldaman's "time to go", then Zul'Farrak's prerequisites)
-- instead of leaving that for the next level or login. Not when nothing changed (the tab could not be opened).
local function chain(b, d)
	if not b then return end
	local run = b.run
	b.run = function(...)
		local st, later = charDB()[d.slug], goLaterDB()[d.slug]
		local ret = run(...)
		if charDB()[d.slug] ~= st or goLaterDB()[d.slug] ~= later then soon(3) end
		return ret
	end
end

local function decorate(m, d)
	chain(m.act, d) chain(m.more, d) chain(m.later, d)
	local Dg = Polestar.Dungeons
	local key = not d.zone and Dg and Dg.Find and Dg.Find(d.en)
	local Theme = Polestar.UI and Polestar.UI.Theme
	if key and Dg.Art then m.art = Dg.Art(key) end
	if Theme and Theme.Media then m.icon = Theme.Media(d.zone and "icon-forever" or "icon-dungeon") end
	m.titleColor, m.iconColor = "text", "dungeon"
	return m
end

local function offerModel(d)
	local lv = UnitLevel("player") or 0
	local early = d.pre and lv < d.min
	local kindEn = d.zone and "ZONE" or "DUNGEON"
	local m = {
		head = KO and ("%d레벨 · %s"):format(early and d.pre or d.min, early and "선행 퀘스트" or kindKo(d))
			or ("LEVEL %d · %s"):format(early and d.pre or d.min, early and "PREREQUISITES" or kindEn),
		facts = KO and ("%d레벨 · %s"):format(d.min, kindKo(d)) or ("Level %d · %s"):format(d.min, d.zone and "Zone" or "Dungeon"),
		title = KO and ("%s %s 탭을 열까요?"):format(d.ko, kindKo(d)) or ("Open the %s tab?"):format(d.en),
		act = { label = KO and "탭 열기" or "Open the tab", run = function() openTab(d) hideCard() return true end },
		more = { label = KO and (d.zone and "이 지역은 안 함" or "이 던전은 안 함") or (d.zone and "Skip this zone" or "Skip this dungeon"), run = function() charDB()[d.slug] = "skip" hideCard() return true end },
		later = { label = KO and "나중에" or "Later", run = function() charDB()[d.slug] = "later:" .. (UnitLevel("player") or 0) end },
		nood = d.slug,
	}
	if d.zone then
		m.giver = KO and ("권장 %d~%d레벨 · 포에버 신규 지역 퀘스트 (Polestar 가이드)\n레벨업 가이드는 원래 탭에서 그대로 이어집니다."):format(d.min, d.max)
			or ("Best at %d-%d · Forever's new zone quests (Polestar's guide)\nYour leveling guide goes on in its own tab."):format(d.min, d.max)
	elseif early then
		m.giver = KO and ("선행 퀘스트를 지금 받을 수 있습니다. 던전은 %d레벨부터.\n선행을 마치고 레벨업 탭으로 돌아가면, %d레벨에 다시 알려 드립니다."):format(d.min, d.min)
			or ("Its prerequisites can be done now; the dungeon is for level %d.\nDo them, go back to your leveling tab, and you'll be told again at %d."):format(d.min, d.min)
	else
		m.giver = KO and ("권장 %d~%d레벨 · 선행 퀘스트 → 던전 퀘스트 수락 → 입구 → 던전 → 제출\n레벨업 가이드는 원래 탭에서 그대로 이어집니다."):format(d.min, d.max)
			or ("Best at %d-%d · prerequisites → pick up → the way in → the run → hand-ins\nYour leveling guide goes on in its own tab."):format(d.min, d.max)
	end
	return decorate(m, d)
end

local function goModel(d)
	local m = {
		head = KO and ("%d레벨 · 던전"):format(d.min) or ("LEVEL %d · DUNGEON"):format(d.min),
		facts = KO and ("%d레벨 · 던전"):format(d.min) or ("Level %d · Dungeon"):format(d.min),
		title = KO and ("%s 던전 갈 레벨이 되었습니다"):format(d.ko) or ("You're ready for %s"):format(d.en),
		giver = KO and "던전 탭으로 가서 던전 퀘스트를 받고 입장하세요.\n던전을 마치고 제출까지 끝나면 탭을 닫으라고 알려 드립니다."
			or "Go to its tab, pick up the dungeon's quests and go in.\nOnce the run's hand-ins are done, you'll be told to close the tab.",
		act = { label = KO and "탭으로 가기" or "Go to the tab", run = function()
			if openTab(d) then charDB()[d.slug] = "go" end
			hideCard() return true end },
		more = { label = KO and "이 던전은 안 함" or "Skip this dungeon", run = function() charDB()[d.slug] = "skip" closeTab(d) hideCard() return true end },
		later = { label = KO and "나중에" or "Later", run = function() goLaterDB()[d.slug] = UnitLevel("player") or 0 end },
		nood = d.slug .. "#go",
	}
	return decorate(m, d)
end

local function doneModel(d)
	local m = {
		head = KO and (kindKo(d) .. " 탭 완료") or ((d.zone and "ZONE" or "DUNGEON") .. " TAB DONE"),
		facts = KO and ("%d레벨 · %s"):format(d.min, kindKo(d)) or ("Level %d · %s"):format(d.min, d.zone and "Zone" or "Dungeon"),
		title = KO and ("%s %s 탭을 마쳤습니다"):format(d.ko, kindKo(d)) or ("The %s tab is done"):format(d.en),
		giver = KO and "이 탭의 퀘스트를 모두 제출했습니다. 탭을 닫고 레벨업 탭으로 돌아가세요."
			or "Every quest of this tab is handed in. Close it and go back to your leveling tab.",
		act = { label = KO and "탭 닫기" or "Close the tab", run = function() charDB()[d.slug] = "done" closeTab(d) hideCard() return true end },
		later = { label = KO and "열어 두기" or "Keep it open", run = function() charDB()[d.slug] = "done" end },
		nood = d.slug .. "#done",
	}
	return decorate(m, d)
end

local function show(m, d, chat)
	if InCombatLockdown() then waiting = true return false end
	local CT = Polestar.UI and Polestar.UI.ClassToast
	if CT and CT.current and CT.current.nood == m.nood and CT.frame and CT.frame:IsShown() then return true end
	local ok, shown = false, false
	if CT and CT.ShowCard then ok, shown = pcall(CT.ShowCard, m) end
	if not (ok and shown) then print(TAG .. chat) end
	return ok and shown, ok and CT ~= nil
end

local function offer(force)
	if not ready() then return end
	local g = goDungeon(force)
	if g then
		local shown, could = show(goModel(g), g, KO and ("%s 던전 갈 레벨이 되었습니다. Polestar 창 위쪽의 \"던전: %s\" 탭으로 가세요."):format(g.ko, g.ko)
			or ("you're ready for %s. Go to its tab at the top of the Polestar window."):format(g.en))
		if not shown and not could then goLaterDB()[g.slug] = UnitLevel("player") or 0 end
		return
	end
	local d = nextDungeon(force)
	if not d then
		if force then print(TAG .. (KO and "지금 레벨에 열 던전 탭이 없습니다." or "no dungeon tab for your level right now.")) end
		return
	end
	local chat
	if d.zone then
		chat = KO and ("%s 지역 레벨이 되었습니다. /nood 던전 으로 지역 탭을 열 수 있습니다."):format(d.ko)
			or ("you're at the level for %s. Type /nood dungeon to open its zone tab."):format(d.en)
	else
		chat = KO and ("%s 던전 탭을 열 수 있습니다. Polestar 창 위쪽 \"+\"에서 \"던전: %s\"를 고르세요."):format(d.ko, d.ko)
			or ("the %s tab can be opened: the \"+\" at the top of the Polestar window, \"Dungeon: %s\"."):format(d.en, d.en)
	end
	local shown, could = show(offerModel(d), d, chat)
	if not shown and not could then charDB()[d.slug] = "later:" .. (UnitLevel("player") or 0) end
end

-- A Nood tab whose guide is done: offer to close it (once per tab). Only a tab seen with steps still to do this session
-- and done now: a tab already complete when it loads (finished long ago, or an old tab whose quests were all done or
-- ended before 1.0.20) gets no card - leaving a dungeon redraws the tabs, and it would pop up out of nowhere then.
local asked, seenOpen = {}, {}
local function checkDone(tabs)
	if type(tabs) ~= "table" then return end
	for _, t in ipairs(tabs) do
		local row = rowOf(t.guideId)
		if row and not t.complete then seenOpen[row.slug] = true end
	end
	for _, t in ipairs(tabs) do
		local d = t.complete and rowOf(t.guideId)
		if d and not d.zone and seenOpen[d.slug] and charDB()[d.slug] ~= "done" and not asked[d.slug] then
			asked[d.slug] = true
			C_Timer.After(2, function()
				show(doneModel(d), d, KO and ("%s 던전 탭을 마쳤습니다. 탭을 닫고 레벨업 탭으로 돌아가세요."):format(d.ko)
					or ("the %s tab is done. Close it and go back to your leveling tab."):format(d.en))
			end)
			return
		end
	end
end

function soon(sec) C_Timer.After(sec or 2, function() offer(false) end) end

local hooked = false
local function hookPolestar()
	if hooked or not (ready() and Polestar.On) then return end
	hooked = true
	pcall(Polestar.On, "TABS_CHANGED", function(tabs) checkDone(tabs) end)
	local E = Polestar.Engine
	if E and E.GetTabs then
		local ok, tabs = pcall(E.GetTabs)
		if ok then checkDone(tabs) end
	end
end

local f = CreateFrame("Frame")
f:RegisterEvent("PLAYER_LOGIN")
f:RegisterEvent("PLAYER_LEVEL_UP")
f:RegisterEvent("PLAYER_REGEN_ENABLED")
f:SetScript("OnEvent", function(_, event)
	if event == "PLAYER_LOGIN" then
		apply(false)
		if NoodGuideUpNext then NoodGuideUpNext.Apply() end
		hookPolestar()
		soon(8)
	elseif event == "PLAYER_LEVEL_UP" then
		soon(3)
	elseif waiting then
		waiting = false
		soon(1)
	end
end)

SLASH_NOODGUIDE1 = "/nood"
SLASH_NOODGUIDE2 = "/noodguide"
SlashCmdList["NOODGUIDE"] = function(msg)
	msg = (msg or ""):lower()
	if msg:find("undo", 1, true) or msg:find("되돌리기", 1, true) then undo()
	elseif msg:find("dungeon", 1, true) or msg:find("던전", 1, true) then offer(true)
	elseif msg:find("prep", 1, true) or msg:find("알림", 1, true) then
		if NoodGuidePrepCard then NoodGuidePrepCard.Toggle() end
	else
		apply(true)
		if NoodGuidePrepCard then NoodGuidePrepCard.Set(true) end
	end
end
