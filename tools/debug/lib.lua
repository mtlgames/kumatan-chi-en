-- Shared by warp.lua, trace.lua and viewer.lua: find the scene task and the screens under it.
-- Every screen is a task of its own class, so its vtable address (constant in arm9) says which screen is open.
local GAME = 0x2184F28
local D = {}

local function ram(p) return p >= 0x2000000 and p < 0x2400000 or p >= 0x27E0000 and p < 0x27E4000 end  -- or DTCM
D.ram = ram

function D.game()
  local g = memory.readdword(GAME)
  return ram(g) and g or nil
end

function D.task()  -- the scene task, nil until the game has made it
  local g = D.game()
  local t = g and memory.readdword(g + 0x58)
  return t and ram(t) and t or nil
end

function D.tree()  -- {address = class}: the scene task and all under it (first child +0x24, next sibling +0x30)
  local t0 = D.task()
  if not t0 then return {} end
  local out, todo, n = { [t0] = memory.readdword(t0) }, { memory.readdword(t0 + 0x24) }, 0
  while #todo > 0 do
    local t = table.remove(todo)
    while ram(t) and not out[t] do
      out[t] = memory.readdword(t)
      n = n + 1
      if n > 2000 then return out end
      todo[#todo + 1] = memory.readdword(t + 0x24)
      t = memory.readdword(t + 0x30)
    end
  end
  return out
end

function D.text(w, k)  -- address of the text of window w, number k: inside it, or in engine.py's BUFFERS on our builds
  if memory.readdword(0x2005648) == 0x218E720 then return w + 0x70 end
  return 0x218E800 + 256 * k
end

function D.find(class) -- address of a live task of that class, or nil
  for a, v in pairs(D.tree()) do if v == class then return a end end
end

return D
