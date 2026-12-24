-- Plays event scripts from their first line to their last, many after one boot: EVENTS = "rabi_a01 furo_a01 ..".
-- Each one starts from a savestate of frame 1, so it goes as from a cold boot: warp.lua enters the scene, textlog.lua
-- logs the texts, a touch answers each text once it is in its window. The log has a part for each event:
--   EVENT <name>, the TEXT lines, then EVENT_END <frames> <state the game goes to>, or EVENT_STUCK after LIMIT frames.
-- WAITSHOT=1: a picture of every text, typed out, as the game waits: <name>_<frame>.png.
local D = dofile(ROOT .. "tools/debug/lib.lua")
local LIMIT, BASE = 40000, "frame1.dst"
local names, at, now, parts = {}, 0, 0, {}
for w in EVENTS:gmatch("%S+") do names[#names + 1] = w end

local on_frame, press = L.on_frame, L.press
local function enter()                             -- the scripts again, with fresh state and frames of their own
  at, now, parts = at + 1, 0, {}
  if not names[at] then L.stop(); return end
  SCENE = "ev_" .. names[at]
  L.on_frame = function(fn) parts[#parts + 1] = fn end
  dofile(ROOT .. "tools/debug/warp.lua")
  dofile(ROOT .. "tools/debug/textlog.lua")
  L.on_frame = on_frame
  L.log("EVENT " .. names[at])
end

local began, ended, ready
local function play(n)
  local t = D.task()
  if not t then return end
  local state = memory.readbyte(t + 0x4C)
  if state == 9 then began = true end
  if began and state ~= 9 and not ended then
    ended = n
    L.log("EVENT_END " .. n .. " " .. state)
  end
  if ended or not began or n < ready or not L.route_done() then return end
  local c = memory.readdword(D.game() + 0x44)
  if not D.ram(c) then return end
  for k = 0, 6 do                                  -- a window's step: 3 typing, 4 waiting for a touch
    local w = memory.readdword(c + 0x64 + 4 * k)
    local step = D.ram(w) and memory.readbyte(w + 0x4D) or 0
    if step == 4 or step == 3 and not WAITSHOT then
      if WAITSHOT then L.shot(names[at] .. "_" .. n .. ".png") end
      L.press("t128,96", 4)
      L.press("-", 6)
      ready = n + 11
      return
    end
  end
end

on_frame(function(n)
  if n == 1 then
    L.save_state(BASE)
    enter()
    began, ended, ready = false, nil, 0
  end
  if not names[at] then return end
  now = now + 1
  L.press = function() end                         -- the warp's route for an event only waits
  for _, fn in ipairs(parts) do fn(now) end
  L.press = press
  play(now)
  if now >= LIMIT and not ended then
    ended = now
    L.log("EVENT_STUCK " .. now)
  end
  if ended and now >= ended + 20 and L.route_done() then
    enter()
    began, ended, ready = false, nil, 0
    if names[at] then L.load_state(BASE) end
  end
end)
