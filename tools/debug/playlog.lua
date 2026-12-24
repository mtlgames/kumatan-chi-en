-- For human QA (the skill's humanqa.py --hook): the text in every window, again each second while it stays open, so a
-- report lists what is on screen first. tools/textcov.py turns the lines into ids. The tour has its own: textlog.lua.
-- SHOWN <window 0-6> <hex of the text>
local D = dofile(ROOT .. "tools/debug/lib.lua")
local last, due = {}, {}

L.on_frame(function(n)
  local g = D.game()
  local c = g and memory.readdword(g + 0x44)
  if not c or not D.ram(c) then return end
  for k = 0, 6 do
    local w = memory.readdword(c + 0x64 + 4 * k)
    local key = nil                                -- cheap to read each frame; the whole text only when it is logged
    if D.ram(w) and memory.readbyte(w + 0x70) ~= 0 and memory.readbyte(w + 0x4D) >= 3 then
      local b = D.text(w, k)
      key = table.concat({ memory.readdword(b), memory.readdword(b + 4), memory.readdword(b + 8), memory.readdword(b + 12),
        memory.readdword(w + 0x6C), memory.readword(w + 0xEE) }, " ")
    end
    if key and (key ~= last[k] or n >= due[k]) then
      local hex = {}
      for i = 0, 255 do
        local b = memory.readbyte(D.text(w, k) + i)
        if b == 0 then break end
        hex[#hex + 1] = string.format("%02x", b)
      end
      due[k] = n + 60
      if #hex > 0 then
        local line = "SHOWN " .. k .. " " .. table.concat(hex)
        if L.event then L.event(line) else L.log(line) end
      end
    end
    last[k] = key
  end
end)
