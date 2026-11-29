-- Nood Guide for Polestar (NoodGuide_Setup): sets a few Polestar options once, so the guide behaves like the Guidelime BalCon guide it is based on.
-- Nood 가이드: 발컨 가이드처럼 동작하도록 Polestar 옵션 몇 가지를 처음 한 번만 맞춥니다 (새로 추가된 옵션은 업데이트 후 한 번).
--   /nood                       다시 적용 · apply again
--   /nood undo (되돌리기)        바꾸기 전 값으로 · back to the values from before
--   /nood 던전 (dungeon)         지금 레벨의 던전 탭 안내 다시 · offer the dungeon tab for your level again
local KO = GetLocale and GetLocale() == "koKR"
local TAG = "|cffffd200" .. "Nood" .. "|r: "

-- { Polestar setting, value, what it does }
local WANT = {
	{ "behavior.suggestFrom", KO and "nood-ko" or "nood",
		"가이드 추천을 Nood 가이드에서 가져옵니다", "guide suggestions come from Nood Guide" },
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
		for i = 1, 6 do db.done[WANT[i][1]] = true end
		db.applied = 2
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
	print(TAG .. (KO and "Polestar 옵션을 바꾸기 전 값으로 되돌렸습니다." or "Polestar options are back to their values from before."))
end


---------------------------------------------------------------------------
-- 던전 탭: 던전 레벨이 되면 "○○ 던전 탭을 열까요?" 창을 띄우고, [탭 열기]를 누르면 그 던전의 Nood 가이드
-- (선행 퀘스트 → 던전 퀘스트 수락 → 입구 → 던전 → 제출)를 Polestar 새 탭에 엽니다. 레벨업 가이드는 그대로.
-- Dungeon tabs: at a dungeon's level, offer its Nood guide in a new Polestar tab. NoodGuideDungeons: Dungeons.lua.
---------------------------------------------------------------------------
local waiting, offering = false, nil

local function charDB()
	NoodGuideCharDB = type(NoodGuideCharDB) == "table" and NoodGuideCharDB or {}
	NoodGuideCharDB.dungeons = type(NoodGuideCharDB.dungeons) == "table" and NoodGuideCharDB.dungeons or {}
	return NoodGuideCharDB.dungeons
end

local function guideId(d) return (KO and "nood-ko/" or "nood/") .. d.slug end

local function openTab(d)
	local E = ready() and Polestar.Engine
	local ok, idx = false, nil
	if E and E.OpenTab then ok, idx = pcall(E.OpenTab, guideId(d), true) end
	if ok and idx then
		charDB()[d.slug] = "open"
		print(TAG .. (KO and (d.ko .. " 던전 탭을 열었습니다. 레벨업 가이드는 원래 탭에 그대로 있습니다.")
			or ("opened the " .. d.en .. " tab. Your leveling guide stays in its own tab.")))
	else
		print(TAG .. (KO and "탭을 열지 못했습니다. Polestar 탭이 가득 찼다면(최대 6개) 하나를 닫고 /nood 던전 을 입력하세요."
			or "could not open the tab. If Polestar's tabs are full (6 at most), close one and type /nood dungeon."))
	end
end

StaticPopupDialogs["NOODGUIDE_DUNGEON"] = {
	text = "%s",
	button1 = KO and "탭 열기" or "Open the tab",
	button2 = KO and "나중에" or "Later",
	button3 = KO and "이 던전은 안 함" or "Skip this dungeon",
	OnAccept = function(_, d) openTab(d) offering = nil end,
	OnCancel = function(_, d, reason)
		if reason == "clicked" and d then charDB()[d.slug] = "later:" .. UnitLevel("player") end
		offering = nil
	end,
	OnAlt = function(_, d) if d then charDB()[d.slug] = "skip" end offering = nil end,
	timeout = 0, whileDead = true, hideOnEscape = true, preferredIndex = 3,
}

local function nextDungeon(force)
	if type(NoodGuideDungeons) ~= "table" then return nil end
	local lv, db = UnitLevel("player") or 1, charDB()
	for _, d in ipairs(NoodGuideDungeons) do
		local st = db[d.slug]
		local later = type(st) == "string" and tonumber(st:match("^later:(%d+)"))
		if lv >= d.min and lv <= d.max + 3 and st ~= "open" and st ~= "skip" and (force or not later or later < lv) then
			return d
		end
	end
end

local function offer(force)
	if not ready() or offering then return end
	local d = nextDungeon(force)
	if not d then
		if force then print(TAG .. (KO and "지금 레벨에 열 던전 탭이 없습니다." or "no dungeon tab for your level right now.")) end
		return
	end
	if InCombatLockdown() then waiting = true return end
	local text = KO and ("|cffffd200Nood 가이드|r\n\n%s 던전 레벨이 되었습니다 (권장 %d~%d).\n\n던전 탭을 열까요?\n선행 퀘스트 → 던전 퀘스트 수락 → 입구 → 던전 → 제출 순서로 새 탭에서 안내합니다.\n레벨업 가이드는 원래 탭에서 그대로 이어집니다.")
		:format(d.ko, d.min, d.max)
		or ("|cffffd200Nood Guide|r\n\nYou're at the level for %s (best at %d-%d).\n\nOpen its dungeon tab?\nA new tab guides the quests before it, picking up its quests, the way in, the run and the hand-ins.\nYour leveling guide goes on in its own tab.")
		:format(d.en, d.min, d.max)
	offering = d
	local popup = StaticPopup_Show("NOODGUIDE_DUNGEON", text, nil, d)
	if popup then popup.data = d else offering = nil end
end

local function soon(sec) C_Timer.After(sec or 2, function() offer(false) end) end

local f = CreateFrame("Frame")
f:RegisterEvent("PLAYER_LOGIN")
f:RegisterEvent("PLAYER_LEVEL_UP")
f:RegisterEvent("PLAYER_REGEN_ENABLED")
f:SetScript("OnEvent", function(_, event)
	if event == "PLAYER_LOGIN" then
		apply(false)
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
	else apply(true) end
end
