-- The status screen's news line, every text of it, one shot each (n<nn>.png), with the mood, hunger and keeper labels.
--   emu.py ROM --out D --script tools/debug/warp.lua --script tools/debug/news.lua --var "SCENE='touch'" [--var PART=1] --frames 9000
-- The game picks a line by number (0x02063644): a number in NEXT is taken before its own choice, and TIMER is what is left
-- of the 240 frames a line stays. The numbers a line talks about are words from FACTS on (docs/re/text.md, news ticker).
-- PART 1 or 2 runs one half, so that two emulators share the work.
local SAVE, NEXT, TIMER, FACTS, SLEEPY = 0x218A284, 0x218E58C, 0x2184D04, 0x218E5A8, 0x2184CC0
local BIG = 0x100000000
local HOLD, FIRST = 130, 1100                      -- frames a line gets to be typed out; the first one (at 940 the room changes)

local L1 = {}                                      -- {number, {offset from FACTS = value}, {offset in the save = value}, sleepy}
local function add(...) L1[#L1 + 1] = { ... } end
for _, i in ipairs({ 1, 2, 3 }) do add(i, {}) end
for _, v in ipairs({ 0, 4, 5 }) do add(4, { [0x58] = v }) end
for _, i in ipairs({ 5, 6, 8 }) do add(i, {}) end
for v = 0, 6 do add(9, { [4] = 1, [8] = v }) end   -- the last practice: trick, result
add(10, {})
for _, v in ipairs({ 10, 40, 60, 90 }) do add(11, { [0x10] = v }) end
for _, i in ipairs({ 12, 13, 14 }) do add(i, {}) end
for v = 0, 4 do add(15, { [0x14] = 2, [0x18] = v }) end
local POPULARITY = { -2000, -500, -50, 0, 50, 500, 5000, 20000 }
for _, v in ipairs(POPULARITY) do add(16, { [0x20] = v }) end
for _, v in ipairs({ 1, 99999, 100000 }) do add(17, { [0x28] = v }) end
for _, v in ipairs({ 1, 9999999 }) do add(18, { [0x24] = v }) end
for v = 1, 3 do add(19, { [0x2C] = v }) end
for _, v in ipairs({ 500, 900 }) do add(20, { [0x1C] = v }) end
for _, i in ipairs({ 21, 22 }) do add(i, {}) end
for _, v in ipairs({ 1, 0x40 }) do add(23, { [0x34] = v }) end
for _, v in ipairs({ 0x30, 0xBF, 0xC0 }) do add(24, { [0x34] = v }) end
for _, i in ipairs({ 25, 26 }) do add(i, {}) end
for _, v in ipairs(POPULARITY) do add(27, { [0x40] = v }) end
for _, v in ipairs({ 1, 99999, 100000 }) do add(28, { [0x48] = v }) end
for _, v in ipairs({ 1, 9999999 }) do add(29, { [0x44] = v }) end
for _, v in ipairs({ 500, 900 }) do add(30, { [0x4C] = v }) end
for _, i in ipairs({ 31, 32, 33, 34 }) do add(i, {}) end
add(36, {}, {}, 1)
for v = 0, 6 do add(36, {}, { [0x30] = v }) end    -- her mood
local LIKES, FOOD = { 550, 450, 300, 150, 50 }, { 650, 450, 350, 200, 100 }
for k, v in ipairs(LIKES) do add(37, {}, { [0x2A] = v }) end
for k, v in ipairs(LIKES) do add(38, {}, { [0x30] = 0, [0x2A] = v, [0x2C] = FOOD[k] }) end
for _, v in ipairs({ 5500, 4500, 3000, 1500, 500 }) do add(39, {}, { [0x28] = v }) end

local lo, hi = 1, #L1
if PART == 1 then hi = math.floor(#L1 / 2) elseif PART == 2 then lo = math.floor(#L1 / 2) + 1 end

L.on_frame(function(n)
  local k = math.floor((n - FIRST) / HOLD)
  local s, at = L1[lo + k], (n - FIRST) % HOLD
  if n < FIRST then return end
  if lo + k > hi then L.log("NEWS END " .. hi - lo + 1); L.stop(); return end
  for off, v in pairs(s[2]) do memory.writedword(FACTS + off, v % BIG) end
  for off, v in pairs(s[3] or {}) do               -- the mood is one byte, the rest are half-words
    if off == 0x30 then memory.writebyte(SAVE + off, v) else memory.writeword(SAVE + off, v) end
  end
  memory.writebyte(SLEEPY, s[4] or 0)
  if at == 0 then
    memory.writedword(NEXT, s[1])
    memory.writedword(TIMER, 0)
  elseif at == HOLD - 2 then
    L.shot(string.format("n%02d.png", lo + k))
    L.log("NEWS " .. lo + k .. " line " .. s[1] .. " frame " .. n)
  end
end)
