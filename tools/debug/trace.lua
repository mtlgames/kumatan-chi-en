-- Logs every change of the scene task's state and steps and every task that appears (+) or goes (-) with its class
-- (vtable address), so a new screen can be given a proof in scenes.lua.
--   emu.py ROM --out D --script tools/debug/trace.lua [--var TREE=0]
-- Addresses: docs/re/engine.md, Scenes.
local D = dofile(ROOT .. "tools/debug/lib.lua")
local last, before, steps = "", {}, {}
L.on_frame(function(n)
  local t = D.task()
  if not t then return end
  local s = string.format("state %d step %d.%d.%d event %d", memory.readbyte(t + 0x4C), memory.readbyte(t + 0x4D),
    memory.readbyte(t + 0x4E), memory.readbyte(t + 0x4F), memory.readdwordsigned(t + 0xB0))
  if s ~= last then
    L.log(string.format("%06d task %x %s", n, t, s))
    last = s
  end
  if TREE == 0 or n % 5 ~= 0 then return end
  local now = D.tree()
  for a, v in pairs(now) do if before[a] ~= v then L.log(string.format("%06d + %x class %x", n, a, v)) end end
  for a, v in pairs(before) do if now[a] ~= v then L.log(string.format("%06d - %x class %x", n, a, v)) end end
  before = now
  for a, v in pairs(now) do                        -- the menu screens' own steps
    if v >= 0x20ACC00 and v < 0x20B6C00 then
      local st = string.format("%d.%d.%d", memory.readbyte(a + 0x4D), memory.readbyte(a + 0x4E), memory.readbyte(a + 0x4F))
      if steps[a] ~= st then L.log(string.format("%06d ~ %x class %x step %s", n, a, v, st)); steps[a] = st end
    end
  end
end)
