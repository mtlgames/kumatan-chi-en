-- display.lua: how both screens are set up, for work on graphics. In emu.py, on a savestate:
--   emu.py ROM --state-in S.dst --script tools/debug/display.lua --frames 30 --out DIR [--var DISPLAY_AT=1700]
-- Logs at frame DISPLAY_AT (10): the display and VRAM bank registers, the sprites that are on, which KiB of the bottom
-- screen's sprite memory hold something, and which of its sprite palettes.
local AT = DISPLAY_AT or 10
local function hex(v) return string.format("%08X", v) end
local function used(from, blocks, size)
  local out = {}
  for b = 0, blocks - 1 do
    local any = false
    for a = from + b * size, from + b * size + size - 4, 4 do
      if memory.readdword(a) ~= 0 then any = true break end
    end
    out[#out + 1] = any and "x" or "."
  end
  return table.concat(out)
end
L.on_frame(function(n)
  if n ~= AT then return end
  for _, a in ipairs({ 0x04000000, 0x04001000, 0x04000304 }) do L.log(hex(a) .. " " .. hex(memory.readdword(a))) end
  local banks = {}
  for a = 0x04000240, 0x04000249 do banks[#banks + 1] = string.format("%03X=%02X", a % 0x1000, memory.readbyte(a)) end
  L.log("VRAMCNT " .. table.concat(banks, " "))
  for _, e in ipairs({ 0x04000000, 0x04001000 }) do
    L.log(string.format("%08X BGCNT %04X %04X %04X %04X BLDCNT %04X BLDALPHA %04X BLDY %04X BRIGHT %04X", e, memory.readword(e + 8),
      memory.readword(e + 10), memory.readword(e + 12), memory.readword(e + 14), memory.readword(e + 0x50),
      memory.readword(e + 0x52), memory.readword(e + 0x54), memory.readword(e + 0x6C)))
  end
  L.log("bottom sprite KiB in use " .. used(0x06600000, 128, 1024))
  L.log("bottom sprite palettes in use " .. used(0x05000600, 16, 32))
  for _, oam in ipairs({ 0x07000000, 0x07000400 }) do
    for i = 0, 127 do
      local a0, a1, a2 = memory.readword(oam + 8 * i), memory.readword(oam + 8 * i + 2), memory.readword(oam + 8 * i + 4)
      if math.floor(a0 / 256) % 4 ~= 2 and a0 % 256 ~= 192 then
        L.log(string.format("OAM %08X %3d %04X %04X %04X", oam, i, a0, a1, a2))
      end
    end
  end
end)
