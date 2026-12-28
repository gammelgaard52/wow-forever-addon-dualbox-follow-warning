local source = ... or "FollowGuard/FollowGuard.lua"
local SECRET = {}

local function newClient(position, savedPartner)
    local client = { members = 0, connected = true, id = "first", name = "Partner", checks = 0, party = {}, messages = {} }
    local ui = { GetCenter = function() return 500, 300 end }
    local function partyMember(unit)
        assert(unit:match("^party[1-4]$"))
        return client.party[unit] or (unit == "party1" and client) or {}
    end
    local function readPartner(field)
        return function(unit)
            return partyMember(unit)[field]
        end
    end
    local function createFrame(kind, name, parent, template)
        assert(kind == "Frame" and name == nil and template == nil)
        local frame = { scripts = {}, events = {}, mouse = false }
        function frame:SetScript(script, callback) self.scripts[script] = callback end
        function frame:RegisterEvent(event) self.events[event] = true end
        if not parent then
            client.events = frame
            return frame
        end
        assert(parent == ui)
        client.warning = frame
        function frame:SetSize() end
        function frame:SetFrameStrata() end
        function frame:SetClampedToScreen() end
        function frame:SetMovable() end
        function frame:RegisterForDrag(button) assert(button == "LeftButton") end
        function frame:Show() self.shown = true end
        function frame:Hide() self.shown = false end
        function frame:EnableMouse(enabled) self.mouse = enabled end
        function frame:StartMoving() self.moving = true end
        function frame:StopMovingOrSizing() self.moving = false end
        function frame:SetUserPlaced(placed) assert(not placed) end
        function frame:ClearAllPoints() self.x, self.y = nil, nil end
        function frame:SetPoint(point, relativeTo, relativePoint, x, y)
            assert(point == "CENTER" and relativeTo == ui and relativePoint == "CENTER")
            self.x, self.y = x, y
        end
        function frame:GetCenter() return 500 + self.x, 300 + self.y end
        function frame:CreateFontString()
            return {
                GetFont = function()
                    return "TestFont", 20
                end,
                SetFont = function(_, font, height, flags)
                    assert(font == "TestFont")
                    self.fontHeight, self.fontFlags = height, flags
                end,
                SetPoint = function() end,
                SetText = function(_, value) self.message = value end,
                SetTextColor = function(_, red, green, blue)
                    assert(red == 1)
                    if green == 0.22 and blue == 0.22 then
                        self.color = "red"
                    else
                        assert(green == 0.84 and blue == 0.08)
                        self.color = "yellow"
                    end
                end,
            }
        end
        return frame
    end
    local env = setmetatable({
        CreateFrame = createFrame, UIParent = ui, SlashCmdList = {},
        FollowGuardPosition = position, FollowGuardPartner = savedPartner,
        Constants = { CharacterNameSeparatorConsts = { CHARACTERNAME_SURNAME_SEPARATOR = " " } },
        type = type, math = math, string = string, pcall = pcall,
        print = function(message) client.messages[#client.messages + 1] = message end,
        issecretvalue = function(value) return value == SECRET end,
        hasanysecretvalues = function(...)
            for index = 1, select("#", ...) do
                if select(index, ...) == SECRET then return true end
            end
            return false
        end,
        GetNumGroupMembers = function() return client.members end,
        IsInRaid = function() return client.raid end,
        IsInInstance = function() return client.instance end,
        UnitIsConnected = readPartner("connected"),
        UnitGUID = function(unit)
            if unit == "target" then return client.target end
            return partyMember(unit).id
        end,
        UnitName = function(unit)
            local partner = partyMember(unit)
            return partner.name, partner.surname
        end,
        UnitDistanceSquared = function(unit)
            local partner = partyMember(unit)
            client.checks = client.checks + 1
            client.sampledUnit = unit
            if partner.blocked then error("Distance unavailable") end
            return partner.distance, partner.checked
        end,
        C_Timer = {
            NewTicker = function(interval, callback)
                assert(interval == 0.1 and not client.tick)
                client.tick = callback
                return { Cancel = function() client.tick = nil end }
            end,
        },
    }, {
        __index = function(_, name)
            assert(name == "FollowGuardPosition" or name == "FollowGuardPartner",
                   "Unapproved global read: " .. name)
        end,
        __newindex = function(table, name, value)
            assert(name == "FollowGuardPosition" or name == "FollowGuardPartner" or name == "SLASH_FOLLOWGUARD1",
                   "Unapproved global write: " .. name)
            rawset(table, name, value)
        end,
    })
    client.env = env
    setfenv(assert(loadfile(source)), env)()
    assert(env.SLASH_FOLLOWGUARD1 == "/followguard")
    function client:event(event)
        assert(self.events.events[event])
        self.events.scripts.OnEvent(self.events, event)
    end
    function client:distanceTo(yards, color, expectedName, shownYards)
        self.distance, self.checked = yards * yards, true
        self.tick()
        if color then
            assert(self.warning.shown and self.warning.color == color, "Expected " .. color .. " at " .. yards)
            assert(self.warning.message == string.format("FollowGuard: %s  -  %.1f yd",
                                                         expectedName or self.name, shownYards or yards))
        else
            assert(not self.warning.shown, "Unexpected warning at " .. yards)
        end
    end
    client:event("PLAYER_LOGIN")
    return client
end

local client = newClient()
assert(client.warning.fontHeight == 20 and client.warning.fontFlags == "THICKOUTLINE")
assert(not client.tick and client.checks == 0)
client.members = 2
client:event("GROUP_ROSTER_UPDATE")
client:distanceTo(21.99)
client.surname = "Wayfarer"
client:distanceTo(22, "yellow", "Partner Wayfarer")
client.surname = SECRET
client:distanceTo(22.5, "yellow")
client.surname = ""
client:distanceTo(29.9, "yellow")
client:distanceTo(29.99, "yellow", nil, 29.9)
client.surname = nil
client:distanceTo(30, "red")
client:distanceTo(30.1, "red")
client:distanceTo(30, "red")
client:distanceTo(29.99, "yellow", nil, 29.9)
client:distanceTo(29.9, "yellow")
client:distanceTo(28, "yellow")
client:distanceTo(22, "yellow")
client:distanceTo(21.99)

client:distanceTo(30, "red")
client.members = 3
local checks = client.checks
client:event("GROUP_ROSTER_UPDATE")
assert(not client.tick and not client.warning.shown and client.checks == checks)
client.members, client.raid = 2, true
client:event("GROUP_ROSTER_UPDATE")
assert(not client.tick and client.checks == checks)
client.raid, client.instance = false, true
client:event("PLAYER_ENTERING_WORLD")
assert(not client.tick and client.checks == checks)
client.instance = false
client:event("PLAYER_ENTERING_WORLD")
assert(client.tick and client.warning.shown)

client.connected = false
checks = client.checks
client.tick()
assert(not client.warning.shown and client.checks == checks)
client.connected = true
client:distanceTo(30, "red")
client.id, client.name = "replacement", "Replacement"
client:distanceTo(21.99)
client:distanceTo(30, "red")
client.id = SECRET
client.tick()
assert(not client.warning.shown)
client.id = "replacement"
client:distanceTo(30, "red")

for _, result in ipairs({
    { checked = false, distance = 810 },
    { checked = true },
    { checked = true, distance = "810" },
    { checked = true, distance = -1 },
    { checked = true, distance = 0 / 0 },
    { checked = true, distance = math.huge },
    { checked = true, distance = SECRET },
    { checked = SECRET, distance = 810 },
    { blocked = true },
}) do
    client.checked, client.distance, client.blocked = result.checked, result.distance, result.blocked
    client.tick()
    assert(not client.warning.shown)
    client.blocked = false
    client:distanceTo(30, "red")
end

local command = client.env.SlashCmdList.FOLLOWGUARD
local warning = client.warning
warning.scripts.OnDragStart()
assert(not warning.moving and not warning.mouse)
command("")
assert(warning.mouse and warning.shown and warning.message == "FollowGuard: Party member  -  30.0 yd")
client.distance = 20 * 20
client.tick()
assert(warning.shown and warning.message:find("Party member", 1, true))
warning.scripts.OnDragStart()
assert(warning.moving)
warning.x, warning.y = -80, 65
warning.scripts.OnDragStop()
assert(not warning.moving)
command("")
assert(not warning.mouse and not warning.shown)
local reloaded = newClient(client.env.FollowGuardPosition)
assert(reloaded.warning.x == -80 and reloaded.warning.y == 65)
reloaded.env.SlashCmdList.FOLLOWGUARD("reset")
assert(not reloaded.env.FollowGuardPosition and reloaded.warning.x == 0 and reloaded.warning.y == 120)
command("")
client.distance = 30 * 30
command("")
assert(warning.shown and warning.color == "red" and warning.message:find("Replacement", 1, true))

client.env.UnitDistanceSquared = false
client:event("GROUP_ROSTER_UPDATE")
assert(not client.tick and not warning.shown)

local group = newClient()
local member = { id = "selected", name = "Selected", surname = "Clearwater", connected = true,
                 distance = 20 * 20, checked = true }
group.members, group.distance, group.checked = 3, 35 * 35, true
group.party.party2 = member
group:event("GROUP_ROSTER_UPDATE")
assert(not group.tick and group.checks == 0)
local selectMember = group.env.SlashCmdList.FOLLOWGUARD
selectMember("help")
local help = table.concat(group.messages, "\n")
assert(help:find("/followguard watch", 1, true) and help:find("without a player name", 1, true))
assert(help:find("/followguard clear", 1, true) and help:find("/followguard reset", 1, true))
assert(not group.warning.shown and not group.env.FollowGuardPartner)
group.target = "selected"
group.messages = {}
selectMember("watch Selected")
assert(table.concat(group.messages, "\n") == help and not group.env.FollowGuardPartner)
selectMember("watch")
assert(group.sampledUnit == "party2" and not group.warning.shown)
assert(group.env.FollowGuardPartner == "selected" and group.messages[#group.messages]:find("Selected Clearwater", 1, true))
member.distance = 30 * 30
group.target = "first"
group.tick()
assert(group.sampledUnit == "party2" and group.warning.message:find("Selected Clearwater", 1, true))
assert(group.warning.shown and group.warning.color == "red")

for _, target in ipairs({ "outsider", SECRET, false }) do
    group.target = target or nil
    selectMember("watch")
    assert(group.env.FollowGuardPartner == "selected")
    assert(group.messages[#group.messages]:find("select a party member", 1, true))
end
group.party.party2 = nil
group:event("GROUP_ROSTER_UPDATE")
local groupChecks = group.checks
assert(not group.warning.shown and group.env.FollowGuardPartner == "selected")
group.tick()
assert(group.checks == groupChecks)
group.members = 5
group.party.party4 = member
group:event("GROUP_ROSTER_UPDATE")
assert(group.sampledUnit == "party4" and group.warning.shown)
member.id = SECRET
group.tick()
assert(not group.warning.shown)
member.id = "selected"
group.tick()
assert(group.warning.shown)

local resumed = newClient(nil, group.env.FollowGuardPartner)
resumed.members, resumed.party.party2 = 3, member
resumed:event("GROUP_ROSTER_UPDATE")
assert(resumed.sampledUnit == "party2" and resumed.warning.shown)
resumed.raid = true
resumed:event("GROUP_ROSTER_UPDATE")
assert(not resumed.tick and not resumed.warning.shown)
resumed.members, resumed.raid = 2, false
resumed:event("GROUP_ROSTER_UPDATE")
resumed:distanceTo(30, "red")
assert(resumed.sampledUnit == "party1" and resumed.env.FollowGuardPartner == "selected")
resumed.members = 3
resumed:event("GROUP_ROSTER_UPDATE")
resumed.env.SlashCmdList.FOLLOWGUARD("clear")
assert(not resumed.env.FollowGuardPartner and not resumed.tick and not resumed.warning.shown)
