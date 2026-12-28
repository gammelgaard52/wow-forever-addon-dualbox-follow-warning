local source = ... or "FollowGuard/FollowGuard.lua"
local SECRET = {}

local function newClient(position)
    local client = { members = 0, connected = true, id = "first", name = "Partner", checks = 0 }
    local ui = { GetCenter = function() return 500, 300 end }
    local function readPartner(field)
        return function(unit)
            assert(unit == "party1")
            return client[field]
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
        function frame:CreateTexture()
            return { SetAllPoints = function() end, SetColorTexture = function() end }
        end
        function frame:CreateFontString()
            return {
                SetPoint = function() end,
                SetText = function(_, value) self.message = value end,
                SetTextColor = function(_, _, green) self.color = green == 0.22 and "red" or "orange" end,
            }
        end
        return frame
    end
    local env = setmetatable({
        CreateFrame = createFrame, UIParent = ui, SlashCmdList = {},
        FollowGuardPosition = position,
        type = type, math = math, string = string, pcall = pcall,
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
        UnitGUID = readPartner("id"),
        UnitName = readPartner("name"),
        UnitDistanceSquared = function(unit)
            assert(unit == "party1")
            client.checks = client.checks + 1
            if client.blocked then error("Distance unavailable") end
            return client.distance, client.checked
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
            assert(name == "FollowGuardPosition", "Unapproved global read: " .. name)
        end,
        __newindex = function(table, name, value)
            assert(name == "FollowGuardPosition" or name == "SLASH_FOLLOWGUARD1",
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
    function client:distanceTo(yards, color)
        self.distance, self.checked = yards * yards, true
        self.tick()
        if color then
            assert(self.warning.shown and self.warning.color == color, "Expected " .. color .. " at " .. yards)
            assert(self.warning.message == string.format("FollowGuard: %s  -  %.1f yd", self.name, yards))
        else
            assert(not self.warning.shown, "Unexpected warning at " .. yards)
        end
    end
    client:event("PLAYER_LOGIN")
    return client
end

local client = newClient()
assert(not client.tick and client.checks == 0)
client.members = 2
client:event("GROUP_ROSTER_UPDATE")
client:distanceTo(23.99)
client:distanceTo(24, "orange")
client:distanceTo(23.5, "orange")
client:distanceTo(27.99, "orange")
client:distanceTo(28, "red")
client:distanceTo(27.5, "red")
client:distanceTo(26.9, "orange")
client:distanceTo(21, "orange")
client:distanceTo(20.99)
client:distanceTo(23)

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
client:distanceTo(22)
client:distanceTo(28, "red")
client.id = SECRET
client.tick()
assert(not client.warning.shown)
client.id = "replacement"
client:distanceTo(28, "red")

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
    client:distanceTo(28, "red")
end

local command = client.env.SlashCmdList.FOLLOWGUARD
local warning = client.warning
warning.scripts.OnDragStart()
assert(not warning.moving and not warning.mouse)
command("")
assert(warning.mouse and warning.shown and warning.message:find("Party member", 1, true))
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
