-- Any scenery at any time of day, to look at the signs in it.
--   emu.py ROM --script tools/debug/warp.lua --script tools/debug/daytime.lua --var "SCENE='ev_ushi_a02'" --var DAY=3 --var SCENERY=11
-- DAY      0-3: the sets a-d of the backgrounds (docs/re/graphics.md, Formats). The background object is at +0x34 of the
--          game; its +0x64 picks the letter when a scene loads its pictures.
-- SCENERY  0-11: index in the list of names at 02078CFC (rabi_bg01 0, rabi_bg02 1, ushi 2, saru 3 and 4, tora 5, furo 6, shop 7,
--          magu 8, wood 9, boro 10, nigi 11), in place of the one the event
--          asks for. From frame BARE (600) on the figures, bubbles (3D, background 0) and texts (background 3) of the
--          bottom screen are off, so nothing stands before a sign.
local D = dofile(ROOT .. "tools/debug/lib.lua")
local DISPCNT = 0x04000000
local function off(bit)
  local v = memory.readdword(DISPCNT)
  if math.floor(v / bit) % 2 == 1 then memory.writedword(DISPCNT, v - bit) end
end
L.on_frame(function(n)
  if SCENERY and n >= (BARE or 600) then off(0x100); off(0x800) end
  if n == 1 and SCENERY then                       -- before this code has run, as in warp.lua
    if memory.readdword(0x2027160) ~= 0xE1A01004 then error("daytime.lua: code at 2027160 is not the original") end
    memory.writedword(0x2027160, 0xE3A01000 + SCENERY)  -- mov r1, r4 -> mov r1, #SCENERY
  end
  local g = D.game()
  local b = g and memory.readdword(g + 0x34)
  if DAY and b and D.ram(b) then memory.writedword(b + 0x64, DAY) end
end)
