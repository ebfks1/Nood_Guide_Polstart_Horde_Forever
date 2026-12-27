-- 지역 이동 전 알림: 다음 지역으로 떠나기 전에, 지금 있는 곳에서 미리 받으면 좋은 퀘스트와 경매장에서 살 아이템을 카드로 알려 줌.
-- 목록은 ZonePrep_Data.lua. Polestar 기본 가이드(호드)를 하는 동안에만, 그 퀘스트를 주는 곳이나 경매장이 있는 도시에서 뜸.
-- Before the next zone: a Polestar heads-up card for a quest worth taking here, or items worth buying at this city's
-- auction house, that Polestar's own guide does not tell you about (its auction card leaves out optional steps).
-- Everything is display only; if Polestar changes and a call fails, no card shows and nothing else is affected.
local KO = GetLocale and GetLocale() == "koKR"
local TAG = "|cffffd200" .. "Nood" .. "|r: "
local EVERY = 5         -- seconds between looks
local AGAIN = 600       -- seconds away from the place before a card put off ("Later") comes back
local TOO_LOW = 9       -- a quest this many levels under you is not worth it
local FIELD = { [1446] = 450 } -- a zone, not a city: only within these yards of an auctioneer (Gadgetzan's), as Polestar's card

local P = {}
NoodGuidePrepCard = P

local function charDB()
	NoodGuideCharDB = type(NoodGuideCharDB) == "table" and NoodGuideCharDB or {}
	NoodGuideCharDB.prep = type(NoodGuideCharDB.prep) == "table" and NoodGuideCharDB.prep or {}
	return NoodGuideCharDB.prep
end

local function toast() return Polestar.UI and Polestar.UI.ClassToast end

-- the leveling guides open in any tab (a dungeon tab may be the active one): { ["30-40/badlands"] = true }
local function openGuides()
	local set = {}
	for _, t in ipairs(Polestar.Engine.GetTabs() or {}) do
		local id = type(t.guideId) == "string" and t.guideId:match("^forever/(.+)$")
		if id and not t.complete and not id:find("^alliance/") then
			set[(id:gsub("^horde/", ""):gsub("/%d+%a?%-", "/"))] = true
		end
	end
	return set
end

local function near(at, x, y)
	return x ~= nil and (x - at.x) ^ 2 + (y - at.y) ^ 2 <= at.r ^ 2
end

local function taken(q)
	local C = Polestar.Compat
	return C.IsQuestCompleted(q) or C.IsOnQuest(q)
end

local function questWanted(q, lv)
	if lv < q.min or lv >= q.lv + TOO_LOW or taken(q.id) then return false end
	for _, p in ipairs(q.pre or {}) do
		if not Polestar.Compat.IsQuestCompleted(p) then return false end
	end
	for _, n in ipairs(q.not_ or {}) do
		if taken(n) then return false end
	end
	return true
end

-- what is still to buy for a bundle: { { row, count } }
local function missing(b, lv)
	local C, out = Polestar.Compat, {}
	if lv >= b.lv + TOO_LOW or C.IsQuestCompleted(b.quest) then return out end
	for _, it in ipairs(b.items) do
		local n = it[2] - (C.GetItemCount(it[1], true) or 0)
		if n > 0 and not C.IsQuestCompleted(it[3]) then out[#out + 1] = { it, n } end
	end
	return out
end

-- Each thing worth telling here now, in list order: { key, quest = row } | { key, bundle = row, need = missing() }
function P.Here()
	local out, data = {}, NoodGuidePrep
	local map, x, y = Polestar.Compat.GetPlayerMapPosition()
	if not map then return out end
	local lv, guides = UnitLevel("player") or 0, nil
	local function open(g)
		guides = guides or openGuides()
		return guides[g]
	end
	for _, q in ipairs(data.quests) do
		if q.map == map and (not q.r or near(q, x, y)) and questWanted(q, lv) then
			for _, g in ipairs(q.guides) do
				if open(g) then out[#out + 1] = { key = "q" .. q.id, quest = q } break end
			end
		end
	end
	for _, b in ipairs(data.auction) do
		for _, at in ipairs(b.at) do
			if at[2] == map and open(at[1]) then
				local need = missing(b, lv)
				if #need > 0 and FIELD[map] and not Polestar.Nav.nearby.Near("auction", FIELD[map]) then need = {} end
				-- per city: put off in Orgrimmar, it is told again in Undercity if still not bought
				if #need > 0 then out[#out + 1] = { key = b.id .. "@" .. map, bundle = b, need = need } end
				break
			end
		end
	end
	return out
end

-- what a card is about, to tell when it is out of date
local function sign(e)
	local s = e.key
	for _, n in ipairs(e.need or {}) do s = s .. ":" .. n[1][1] .. "x" .. n[2] end
	return s
end

local function hide()
	local CT = toast()
	if CT and CT.Hide then CT.Hide() end
end

-- a button that settles this card for good (on this character), then does `run`
local function settle(key, run)
	return function()
		charDB()[key] = true
		hide()
		if run then pcall(run) end
		return true
	end
end

local function model(e)
	local m = { titleColor = "text", iconColor = "accent", noodPrep = e.key, sign = sign(e), nood = "prep:" .. e.key }
	local Theme = Polestar.UI.Theme
	local to = (e.quest or e.bundle)[KO and "toKo" or "toEn"]
	m.head = KO and ("떠나기 전에 · " .. to) or ("BEFORE YOU GO · " .. to)
	m.facts = KO and ("떠나기 전에 · " .. to) or ("Before you go · " .. to)
	if e.quest then
		local q = e.quest
		m.icon = Theme.Media("icon-forever")
		m.title = KO and ("퀘스트 받아 가기: " .. q.ko) or ("Take this quest: " .. q.en)
		m.giver = KO and ("받는 곳: %s\n쓰는 곳: %s, %s\n퀘스트 레벨 %d · 경험치 %d"):format(q.npcKo, q.toKo, q.whereKo, q.lv, q.xp)
			or ("From: %s\nFor: %s, %s\nQuest level %d · %d XP"):format(q.npcEn, q.toEn, q.whereEn, q.lv, q.xp)
		m.act = { label = KO and "화살표로 안내" or "Show the way", run = settle(e.key, function()
			Polestar.Nav.API.Navigate("NoodGuide", q.map, q.x / 100, q.y / 100, KO and q.npcKo or q.npcEn)
		end) }
		m.more = { label = KO and "안 받음" or "Skip it", run = settle(e.key) }
	else
		local b, names = e.bundle, {}
		m.spells = {}
		for _, n in ipairs(e.need) do
			local it, count = n[1], n[2]
			names[#names + 1] = (KO and it[4] or it[5]) .. (count > 1 and (" x" .. count) or "")
			m.spells[#m.spells + 1] = { item = it[1], count = count }
		end
		local list = table.concat(names, ", ")
		if b.pagesKo then list = (KO and b.pagesKo or b.pagesEn) .. " " .. list end
		m.icon = "Interface\\AddOns\\Polestar\\Media\\Map\\icon-auction"
		m.title = KO and "경매장에서 사 가기" or "Buy at the auction house"
		m.giver = KO and ("%s\n퀘스트: %s\n퀘스트 레벨 %d · 경험치 %s%d. 비싸면 넘어가도 됩니다."):format(list, b.ko, b.lv, #b.items > 1 and "모두 합쳐 " or "", b.xp)
			or ("%s\nQuest: %s\nQuest level %d · %d XP%s. Skip it if the price is high."):format(list, b.en, b.lv, b.xp, #b.items > 1 and " in all" or "")
		m.act = { label = KO and "경매장으로 안내" or "Show the way", run = function()
			-- the card stays up as the shopping list; it goes once everything is bought, or on leaving the city
			pcall(Polestar.Nav.nearby.Go, "auction")
			return true
		end }
		m.more = { label = KO and "안 삼" or "Skip it", run = settle(b.id) } -- in every city
	end
	m.later = { label = KO and "나중에" or "Later" }
	m.off = { label = KO and "이 알림 끄기" or "Turn these off", run = function() P.Set(false) end }
	return m
end

-- on / off for the account; off by the card's button, on again by /nood
function P.Set(on)
	NoodGuideDB = type(NoodGuideDB) == "table" and NoodGuideDB or {}
	local was = not NoodGuideDB.prepOff
	NoodGuideDB.prepOff = not on or nil
	if was == on then return end
	print(TAG .. (on and (KO and "지역 이동 전 알림을 켰습니다." or "\"before you go\" cards are on.")
		or (KO and "지역 이동 전 알림을 껐습니다. 다시 켜기: /nood 알림" or "\"before you go\" cards are off. On again: /nood prep")))
end

function P.Toggle() P.Set(type(NoodGuideDB) == "table" and NoodGuideDB.prepOff or false) end

P.Model = model -- for a test build's preview

local told = {}   -- key -> when it was last told, kept fresh while still there
local live        -- the model on screen
local clock = 0   -- seconds of looks

local function look()
	clock = clock + EVERY
	local CT = toast()
	if not (CT and CT.ShowCard) then return end
	local mine = live ~= nil and CT.current == live
	if live and not mine then
		-- Another card took its place: this one was not answered, so it comes back after that one.
		if CT.current then told[live.noodPrep] = nil end
		live = nil
	end
	if type(NoodGuideDB) == "table" and NoodGuideDB.prepOff then return end
	local C = Polestar.Compat
	if C.InCombat() or C.IsInInstance() or (UnitOnTaxi and UnitOnTaxi("player")) then
		if mine and not C.InCombat() then live = nil hide() end
		return
	end
	local next_, stillHere
	for _, e in ipairs(P.Here()) do
		local t = told[e.key]
		if t and clock - t <= AGAIN then
			told[e.key] = clock
			if mine and live.sign == sign(e) then stillHere = true end
		elseif not next_ and not charDB()[e.key] and not (e.bundle and charDB()[e.bundle.id]) then
			next_ = e
		end
	end
	if mine then
		if stillHere then return end
		-- taken, bought (some of it) or left: the card goes; what is still to buy is told afresh
		local key = live.noodPrep
		live = nil
		hide()
		for _, e in ipairs(P.Here()) do
			if e.key == key then next_ = e end
		end
	end
	if not next_ or CT.current then return end
	local m = model(next_)
	if CT.ShowCard(m) then
		live = m
		told[next_.key] = clock
	end
end
P.Look = look

local f = CreateFrame("Frame")
f:RegisterEvent("PLAYER_LOGIN")
f:SetScript("OnEvent", function()
	if UnitFactionGroup("player") ~= "Horde" or type(Polestar) ~= "table" or type(NoodGuidePrep) ~= "table" then return end
	-- after the dungeon tab's own card (Setup.lua, 8 seconds)
	C_Timer.After(12, function()
		C_Timer.NewTicker(EVERY, function() pcall(look) end)
	end)
end)
