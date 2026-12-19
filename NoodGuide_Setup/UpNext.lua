-- Nood Guide: in the guide window's "Up next" list (다음 단계), a step whose work you have already done
-- shows "already done" and is dimmed; a step partly done shows how much. Display only: Polestar still decides
-- the live step, and a step done ahead is passed when the route reaches it, as before.
-- Nood 가이드: 다음 단계 목록에서 이미 해 둔 단계는 "이미 완료"로 흐리게, 일부만 한 단계는 몇 개 했는지 보여 줍니다.
-- 표시만 바꿉니다. 지금 단계를 정하는 건 Polestar 그대로이고, 미리 한 단계는 도착하면 넘어갑니다.
--
-- Built on Polestar's Skin API 2 layout hook guideUpRow (docs/skins/reference.md, "Layouts"): a layout carries
-- the guide window's structure only, every skin stays in use over it. The layout is chosen once, only while the
-- player uses Polestar's own layout; /nood undo goes back to it.
local ADDON = ...
local KO = GetLocale and GetLocale() == "koKR"
local ID = "nood"
local TICK = "|TInterface\\RaidFrame\\ReadyCheck-Ready:0|t"

local function Theme()
	local T = type(Polestar) == "table" and Polestar.Theme
	if type(T) ~= "table" or type(T.RegisterLayout) ~= "function" or type(T.HasCapability) ~= "function" then return nil end
	if not (T.HasCapability("layouts") and T.HasCapability("surfaces.guideUpRow")) then return nil end
	return T
end

-- The step's own work: every goal that applies, is not optional and is not a note or a walk. Done or skipped
-- counts as done. -> done, total
local SKIP_T = { note = true, ["goto"] = true, fly = true, hearth = true }
local function progressOf(view)
	local done, total = 0, 0
	for _, g in ipairs(type(view) == "table" and type(view.goals) == "table" and view.goals or {}) do
		if type(g) == "table" and g.status ~= "na" and not g.optional and not SKIP_T[g.t or ""] then
			total = total + 1
			if g.status == "done" or g.status == "skipped" then done = done + 1 end
		end
	end
	return done, total
end

local function upRow(row, view)
	if type(row) ~= "table" or not row.Text then return end
	local done, total = progressOf(view)
	local full = total > 0 and done == total
	if row.Icon and row.Icon.SetAlpha then row.Icon:SetAlpha(full and 0.4 or 1) end
	if row.Num and row.Num.SetAlpha then row.Num:SetAlpha(full and 0.5 or 1) end
	if done == 0 then return end
	local text = row.Text:GetText() or ""
	if full then
		text = text .. "  " .. TICK .. (KO and " 이미 완료" or " already done")
		local T = Theme()
		if T and T.Color then row.Text:SetTextColor(T.Color("textMuted")) end
	else
		text = text .. "  " .. TICK .. " " .. done .. "/" .. total
	end
	row.Text:SetText(text)
end

local T = Theme()
if T then
	local spec = {
		api = 2,
		name = KO and "Nood 가이드" or "Nood Guide",
		addon = ADDON,
		author = "AGI1",
		desc = KO and "다음 단계 목록에서 이미 한 단계를 \"이미 완료\"로 흐리게 보여 줍니다. 창 모양은 Polestar 기본 그대로입니다."
			or "Up next marks steps you have already done; the window is otherwise Polestar's own.",
		hooks = { guideUpRow = upRow },
	}
	-- Its card in the guide window's Presets, so it can be picked there without a command.
	if T.HasCapability("layouts.preset") then
		spec.preset = { label = spec.name, help = spec.desc, set = { ["ui.upcomingOpen"] = true } }
	end
	pcall(T.RegisterLayout, ID, spec)
end

-- Chosen once per account, only over Polestar's own layout (a layout the player picked stays theirs).
NoodGuideUpNext = {}
function NoodGuideUpNext.Apply()
	local Th = Theme()
	if not (Th and Th.SetLayout and Th.LayoutId) then return end
	NoodGuideDB = type(NoodGuideDB) == "table" and NoodGuideDB or {}
	if NoodGuideDB.layoutTried then return end
	NoodGuideDB.layoutTried = true
	if Th.LayoutId() ~= nil then return end
	local ok, set = pcall(Th.SetLayout, ID)
	if ok and set then
		NoodGuideDB.layoutSet = true
		print("|cffffd200Nood|r: " .. (KO and "다음 단계 목록에 이미 한 단계를 \"이미 완료\"로 표시합니다 (Polestar 레이아웃: Nood 가이드)"
			or "Up next now marks steps you have already done (Polestar layout: Nood Guide)"))
	end
end
function NoodGuideUpNext.Undo()
	local Th = Theme()
	NoodGuideDB = type(NoodGuideDB) == "table" and NoodGuideDB or {}
	if Th and Th.SetLayout and Th.LayoutId and NoodGuideDB.layoutSet and Th.LayoutId() == ID then pcall(Th.SetLayout) end
	NoodGuideDB.layoutSet = nil
end
