-- String viewer for the texts of three lines, which no speech bubble holds: shows them in the real windows of the scene
-- item_info, the hanging board (WINDOW=2), or item_info3, the text of an item (WINDOW=4; its window is as high as the
-- text it was opened with, so the item there has three lines). Run it through tools/view.py, with VIEW = path
-- of a Lua file returning {{id, hex}, ...}.
-- How: the window's own text buffer is filled anew and its step set back to 2, "measure and open", as setStep 01FF8AF4
-- does it; flag 8 types three characters a frame. Logs "SHOW <n> <id>" and writes v<nnnn>.png once the text stands.
local D = dofile(ROOT .. "tools/debug/lib.lua")
local LIST = dofile(VIEW)
local START = 700                                  -- the scene's own texts are typed out by then
local WAITING = 4                                  -- step of the message window (+0x4D)

local cur, since, waited = 0, 0, 0

local function window()
  local c = memory.readdword(D.game() + 0x44)
  return memory.readdword(c + 0x64 + 4 * WINDOW)
end

local function set(addr, bits)
  local v = memory.readdword(addr)
  for _, b in ipairs(bits) do if math.floor(v / b) % 2 == 0 then v = v + b end end
  memory.writedword(addr, v)
end

local function wipe(w)                             -- the canvas at +0x60: pixels, width, height in tiles; its first tile is blank
  local c = memory.readdword(w + 0x60)
  local a, n = memory.readdword(c), memory.readdword(c + 4) * memory.readdword(c + 8)
  local blank = memory.readdword(a)
  for k = 0, n * 8 - 1 do memory.writedword(a + 4 * k, blank) end
end

local function show(w, e)
  wipe(w)
  local a, n = D.text(w, WINDOW), #e[2] / 2
  for k = 0, n - 1 do memory.writebyte(a + k, tonumber(e[2]:sub(2 * k + 1, 2 * k + 2), 16)) end
  memory.writebyte(a + n, 0)
  memory.writedword(w + 0xD4, 0)                   -- the next character
  memory.writedword(w + 0xD8, 0)
  if WINDOW == 2 then memory.writebyte(w + 0xE9, 6) end  -- the top of the text; centring adds to it with every text
  set(w + 0x6C, { 8 })
  memory.writebyte(w + 0x4D, 2)
  memory.writebyte(w + 0x4E, 0)
  memory.writebyte(w + 0x4F, 0)
  for k = 1, 3 do memory.writedword(w + 0x50 + 4 * k, 0) end
  set(w + 0x40, { 0x800, 0x1000, 0x2000 })
end

L.on_frame(function(n)
  if n < START or cur > #LIST then return end
  local w = window()
  if not D.ram(w) then error("boxview.lua: no window " .. WINDOW) end
  if cur == 0 then cur = 1; show(w, LIST[1]); since = 0; return end
  since = since + 1
  if since > 400 then error("boxview.lua: never shown: " .. LIST[cur][1]) end
  if memory.readbyte(w + 0x4D) == WAITING then waited = waited + 1 else waited = 0 end
  if waited == 4 then
    L.shot(string.format("v%04d.png", cur))
    L.log("SHOW " .. cur .. " " .. LIST[cur][1])
  elseif waited == 6 then
    cur, since, waited = cur + 1, 0, 0
    if cur > #LIST then L.log("VIEW END " .. #LIST .. " strings, frame " .. n); L.stop(); return end
    show(w, LIST[cur])
  end
end)
