-- Logs every text a window shows, once per window and box: run it beside warp.lua on any build of ours.
--   emu.py build/marker.nds --out ... --script tools/debug/warp.lua --script tools/debug/textlog.lua --var "SCENE='shop'"
-- TEXT <frame> <window 0-6> <canvas w>x<h in tiles> <x in the first tile> <text w>x<h in px> <lines> <flags> <align> <hex of the text>
-- Windows 0-2 have speech bubbles (upper or lower screen), 3-6 are plain fields. docs/re/engine.md, The message window.
local D = dofile(ROOT .. "tools/debug/lib.lua")
local seen, last, due = {}, {}, {}

L.on_frame(function(n)
  if due[n] then L.shot("t" .. n - TEXTSHOT .. ".png") end  -- TEXTSHOT = frames a text gets to be typed out before its shot
  local g = D.game()
  local c = g and memory.readdword(g + 0x44)
  if not c or not D.ram(c) then return end
  for k = 0, 6 do
    local w = memory.readdword(c + 0x64 + 4 * k)
    local key = 0                                  -- cheap to read each frame; the text itself only when this changes
    if D.ram(w) and memory.readbyte(w + 0x70) ~= 0 and memory.readbyte(w + 0x4D) >= 3 then
      local b = D.text(w, k)
      key = table.concat({ memory.readdword(b), memory.readdword(b + 4), memory.readdword(b + 8), memory.readdword(b + 12),
        memory.readdword(w + 0x6C), memory.readword(w + 0xEE), memory.readdword(w + 0x60) }, " ")
    end
    if key ~= last[k] and key ~= 0 then
      local hex = {}
      for i = 0, 255 do
        local b = memory.readbyte(D.text(w, k) + i)
        if b == 0 then break end
        hex[#hex + 1] = string.format("%02x", b)
      end
      local canvas = memory.readdword(w + 0x60)
      local cw, ch = 0, 0
      if D.ram(canvas) then cw, ch = memory.readdword(canvas + 4), memory.readdword(canvas + 8) end
      local line = string.format("%d %dx%d %d %dx%d %d %x %d %s", k, cw, ch, memory.readbyte(w + 0xE8),
        memory.readbyte(w + 0xEE), memory.readbyte(w + 0xEF), memory.readdword(w + 0xD8) + 1, memory.readdword(w + 0x6C) % 0x10000,
        memory.readdword(w + 0xDC), table.concat(hex))
      if not seen[line] then
        seen[line] = true
        L.log("TEXT " .. n .. " " .. line)
        if TEXTSHOT then due[n + TEXTSHOT] = true end
      end
    end
    last[k] = key
  end
end)
