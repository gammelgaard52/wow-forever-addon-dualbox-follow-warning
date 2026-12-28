local partner = "party1"
local member, level, ticker, preview

local warning = CreateFrame("Frame", nil, UIParent)
warning:SetSize(400, 52)
warning:SetFrameStrata("HIGH")
warning:SetClampedToScreen(true)
warning:SetMovable(true)
warning:RegisterForDrag("LeftButton")
warning:Hide()

local background = warning:CreateTexture(nil, "BACKGROUND")
background:SetAllPoints()
background:SetColorTexture(0.06, 0.03, 0.03, 0.9)
local text = warning:CreateFontString(nil, "OVERLAY", "GameFontNormalHuge")
text:SetPoint("CENTER")

local function restorePosition()
    local x, y = 0, 120
    local position = FollowGuardPosition
    if type(position) == "table" and type(position.x) == "number" and type(position.y) == "number"
        and math.abs(position.x) < math.huge and math.abs(position.y) < math.huge then
        x, y = position.x, position.y
    end
    warning:ClearAllPoints()
    warning:SetPoint("CENTER", UIParent, "CENTER", x, y)
end

local function savePosition()
    warning:StopMovingOrSizing()
    warning:SetUserPlaced(false)
    local x, y = warning:GetCenter()
    local parentX, parentY = UIParent:GetCenter()
    if not hasanysecretvalues(x, y, parentX, parentY) and x and y and parentX and parentY then
        FollowGuardPosition = { x = x - parentX, y = y - parentY }
    end
end

warning:SetScript("OnDragStart", function()
    if preview then warning:StartMoving() end
end)
warning:SetScript("OnDragStop", savePosition)

local function showWarning(name, yards, red)
    text:SetText(string.format("FollowGuard: %s  -  %.1f yd", name, yards))
    text:SetTextColor(1, red and 0.22 or 0.62, red and 0.22 or 0.13)
    warning:Show()
end

local function clearWarning()
    member, level = nil, 0
    if not preview then warning:Hide() end
end

local function sample()
    if IsInInstance() then
        clearWarning()
        return
    end
    local connected = UnitIsConnected(partner)
    if issecretvalue(connected) or not connected then
        clearWarning()
        return
    end
    local id, name = UnitGUID(partner), UnitName(partner)
    if hasanysecretvalues(id, name) or not id or not name then
        clearWarning()
        return
    end
    local ok, distance, checked = pcall(UnitDistanceSquared, partner)
    if not ok or hasanysecretvalues(distance, checked) or checked ~= true
        or type(distance) ~= "number" or distance < 0 or distance ~= distance or distance == math.huge then
        clearWarning()
        return
    end

    if id ~= member then member, level = id, 0 end
    if distance >= 28 * 28 or (level == 2 and distance >= 27 * 27) then
        level = 2
    elseif distance >= 24 * 24 or (level > 0 and distance >= 21 * 21) then
        level = 1
    else
        level = 0
    end

    if not preview then
        if level > 0 then
            showWarning(name, math.sqrt(distance), level == 2)
        else
            warning:Hide()
        end
    end
end

local function refreshMonitoring()
    if GetNumGroupMembers() == 2 and not IsInRaid() and not IsInInstance()
        and type(UnitDistanceSquared) == "function" then
        if not ticker then ticker = C_Timer.NewTicker(0.1, sample) end
        sample()
    else
        if ticker then ticker:Cancel() end
        ticker = nil
        clearWarning()
    end
end

SLASH_FOLLOWGUARD1 = "/followguard"
SlashCmdList.FOLLOWGUARD = function(command)
    if command == "reset" then
        warning:StopMovingOrSizing()
        FollowGuardPosition = nil
        restorePosition()
    elseif command == "" then
        preview = not preview
        warning:EnableMouse(preview)
        if preview then
            showWarning("Party member", 28, true)
        else
            savePosition()
            refreshMonitoring()
        end
    end
end

local events = CreateFrame("Frame")
events:RegisterEvent("PLAYER_LOGIN")
events:RegisterEvent("PLAYER_ENTERING_WORLD")
events:RegisterEvent("GROUP_ROSTER_UPDATE")
events:SetScript("OnEvent", function(_, event)
    if event == "PLAYER_LOGIN" then restorePosition() end
    refreshMonitoring()
end)
