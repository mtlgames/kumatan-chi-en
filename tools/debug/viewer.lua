-- String viewer: shows any list of strings in the game's own speech bubble. Run it through tools/view.py, which loads
-- warp.lua (event 0, two characters on screen), then this with VIEW = path of a Lua file returning {{id, hex}, ...}.
-- How: the loaded script gets a loop of STEPS "say" commands whose string pointers lead to our own buffers; each buffer
-- is refilled as soon as the game has copied it. No hooks, so it also runs at full speed under the JIT.
-- Logs "SHOW <n> <id>" and writes v<nnnn>.png once the bubble is typed out, then closes it with A (about 40 frames a
-- string). The game skips a string equal to the one before it, so the list must not repeat a text.
local D = dofile(ROOT .. "tools/debug/lib.lua")
local LIST = dofile(VIEW)
local STEPS, SIZE = 4, 160
local BUF = 0x208A3A8 - STEPS * SIZE               -- the end of warp.lua's free space
local SAY = 9
local TYPING, WAITING = 3, 4                       -- steps of the message window (+0x4D)

local first, str0                                  -- command and string index where the loop starts
local cur, since, last = 0, 0, nil                 -- the string on screen, frames since it opened, last command index
local skipped, waited, shown = false, 0, false

local function fill(slot, i)                       -- string i of LIST into a buffer (past the end: the last one)
  local e, a = LIST[math.min(i, #LIST)], BUF + slot * SIZE
  local n = #e[2] / 2
  if n >= SIZE then error("viewer.lua: string too long: " .. e[1]) end
  for k = 0, n - 1 do memory.writebyte(a + k, tonumber(e[2]:sub(2 * k + 1, 2 * k + 2), 16)) end
  memory.writebyte(a + n, 0)
end

local function setup(cmds, strs)
  local s = STR0 or 1                              -- string 0 is the event's title (shop events have none: STR0=0)
  for i = 0, 200 do
    if memory.readbyte(cmds + 4 * i + 1) == SAY then first, str0 = i, s; break end
  end
  local say = memory.readdword(cmds + 4 * first)
  for k = 0, STEPS - 1 do
    memory.writedword(cmds + 4 * (first + k), say)
    memory.writedword(strs + 4 * (str0 + k), BUF + k * SIZE)
    fill(k, k + 1)
  end
end

local function window(g, i)                        -- the message window that holds string i (up to a "%1" name)
  local c, hex = memory.readdword(g + 0x44), LIST[i][2]
  for k = 0, 7 do
    local w = memory.readdword(c + 0x64 + 4 * k)
    if D.ram(w) and memory.readbyte(w + 0x4D) >= 2 then
      local same = true
      for j = 0, #hex / 2 - 1 do
        local b = tonumber(hex:sub(2 * j + 1, 2 * j + 2), 16)
        if b == 0x25 or not same then break end
        same = memory.readbyte(D.text(w, k) + j) == b
      end
      if same then return w end
    end
  end
end

L.on_frame(function(n)
  local g = D.game()
  local p = g and memory.readdword(g + 0x48)       -- the script player
  if not p or not D.ram(p) then return end
  local scr = memory.readdword(p + 0x60)
  if not D.ram(scr) then return end
  local cmds, strs = memory.readdword(scr + 0x9C), memory.readdword(scr + 0xA0)
  if not first then
    if D.ram(cmds) and D.ram(strs) and memory.readbyte(p + 0x4C) == 2 then setup(cmds, strs) end
    return
  end
  local at = memory.readdword(p + 0x6C)
  if at > first and at ~= last then                -- a new bubble: its text has been copied
    if cur > 0 and not shown then error("viewer.lua: closed before it was typed out: " .. LIST[cur][1]) end
    local slot = at - first - 1
    cur, since, skipped, waited, shown = cur + 1, 0, false, 0, false
    if cur > #LIST then L.log("VIEW END " .. #LIST .. " strings, frame " .. n); cur = 0; L.stop(); return end
    fill(slot, cur + STEPS)
    if slot == STEPS - 1 then                      -- back to the start of the loop
      memory.writedword(p + 0x6C, first)
      memory.writedword(p + 0x70, str0)
      at = first
    end
    last = at
  end
  if cur == 0 then return end
  since = since + 1
  if since > 600 then error("viewer.lua: never shown: " .. LIST[cur][1]) end
  local w = window(g, cur)
  local step = w and memory.readbyte(w + 0x4D)
  if step == TYPING and not skipped then
    skipped = true                                 -- the press types the rest at once; it would close a very short text
    if #LIST[cur][2] > 16 then L.press("a", 2); L.press("-", 2) end
  elseif step == WAITING and not shown then
    waited = waited + 1
    if waited == 3 then
      shown = true
      L.shot(string.format("v%04d.png", cur))
      L.log("SHOW " .. cur .. " " .. LIST[cur][1])
      L.press("-", 2); L.press("a", 2); L.press("-", 2)
    end
  end
end)
