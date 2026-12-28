local member, level, ticker, preview

local warning = CreateFrame("Frame", nil, UIParent)
warning:SetSize(400, 52)
warning:SetFrameStrata("HIGH")
warning:SetClampedToScreen(true)
warning:SetMovable(true)
warning:RegisterForDrag("LeftButton")
warning:Hide()

local text = warning:CreateFontString(nil, "OVERLAY", "GameFontNormalHuge")
text:SetFontHeight(text:GetFontHeight(false) * 0.8)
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
    text:SetTextColor(1, red and 0.22 or 1, red and 0.22 or 0)
    warning:Show()
end

local function clearWarning()
    member, level = nil, 0
    if not preview then warning:Hide() end
end

local function partySize()
    local size = GetNumGroupMembers()
    if size >= 2 and size <= 5 and not IsInRaid() and not IsInInstance() then
        return size
    end
end

local function findPartyMember(id, size)
    if issecretvalue(id) or type(id) ~= "string" then return end
    for index = 1, size - 1 do
        local unit = "party" .. index
        local guid = UnitGUID(unit)
        if not issecretvalue(guid) and guid == id then return unit end
    end
end

local function displayName(unit)
    local firstName, surname = UnitName(unit)
    if issecretvalue(firstName) or not firstName or firstName == "" then return end
    if not issecretvalue(surname) and surname and surname ~= "" then
        return firstName .. Constants.CharacterNameSeparatorConsts.CHARACTERNAME_SURNAME_SEPARATOR .. surname
    end
    return firstName
end

local function sample()
    local size = partySize()
    local partner = size and (size == 2 and "party1" or findPartyMember(FollowGuardPartner, size))
    if not partner then
        clearWarning()
        return
    end
    local connected = UnitIsConnected(partner)
    if issecretvalue(connected) or not connected then
        clearWarning()
        return
    end
    local id, name = UnitGUID(partner), displayName(partner)
    if issecretvalue(id) or not id or not name then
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
    elseif distance >= 23 * 23 or (level > 0 and distance >= 21 * 21) then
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
    local size = partySize()
    if size and (size == 2 or type(FollowGuardPartner) == "string")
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
    if command == "watch" then
        local size = partySize()
        local id = size and UnitGUID("target")
        local unit = size and findPartyMember(id, size)
        if not unit then
            print("FollowGuard: select a party member outdoors, then use /followguard watch.")
            return
        end
        FollowGuardPartner = id
        local name = displayName(unit)
        print("FollowGuard: watching " .. (name or "the selected party member") .. " in larger parties.")
        refreshMonitoring()
    elseif command == "clear" then
        FollowGuardPartner = nil
        print("FollowGuard: saved party member cleared.")
        refreshMonitoring()
    elseif command == "reset" then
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
    else
        print("FollowGuard watches automatically in a party of two. Choose a partner in parties of 3-5.")
        print("/followguard watch - Select a party member, then type this exact command without a player name.")
        print("/followguard clear - Forget the saved party member.")
        print("/followguard - Toggle the movable warning preview.")
        print("/followguard reset - Reset the warning position.")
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
