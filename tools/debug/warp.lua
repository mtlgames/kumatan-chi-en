-- Debug warp: a cold boot lands in any scene about 80 frames in, with a new save plus the scene's own changes.
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='menu'" --frames 900 --sheet
--   ad hoc: --var STATE=9 --var EVENT=12 instead of SCENE. Scenes and their proof flags: tools/debug/scenes.tsv.
-- How it works (docs/re/engine.md, Scenes): on frame 1 it patches the game's code in RAM, before that code has run, so
-- no exec hook is needed (DeSmuME's JIT misses them). The title skips from its logo to its end, and the call that
-- opens the file screen goes to a stub: make a new save, write the pokes, set the event id, enter the scene's state.
-- Proof: each frame it checks the scene's proof (scenes.lua) against the live game: main state, steps, the class of an
-- open screen, the running event script. The result goes to one byte, 0208A3A7, because the game's objects are on the
-- heap and move between builds. scene_states.py names that byte: "SCENE_OK <scene>" is logged when it turns 1.

local D = dofile(ROOT .. "tools/debug/lib.lua")
local SAVE, KUMATAN = 0x218A284, 0x218E2A0         -- the save in RAM; pointer to the Kumatan object
local CAVE, CAVE_END = 0x2089FF4, 0x208A3A8        -- zero bytes in arm9 that nothing reads
local PROOF = CAVE_END - 1                         -- 1 while the scene's proof holds
local NEW_SAVE, CHANGE_SCENE = 0x2040040, 0x2046634
local NOW = 0x203E474                              -- the clock, in seconds
local PATCHES = {
  { 0x20450A8, 0xE3A02003, 0xE3A0200C },           -- title: after step 2 go to step 12 (close the screen)
  { 0x20455BC, 0x0A000002, 0xE1A00000 },           -- title: step 12 always goes on to step 13
}
local HOOK, HOOK_WAS = 0x204560C, 0xEB000408       -- title step 13: changeScene(task, 3)

local function branch(from, to) return 0xEB000000 + math.floor((to - from - 8) / 4) % 0x1000000 end

local function stub(state, event, pokes)
  local w, lits = {}, {}
  local function put(v) w[#w + 1] = v end
  local function here() return CAVE + 4 * #w end
  local function ldr(op, v) lits[#lits + 1] = { #w + 1, op, v }; put(0) end
  local function jump(op, to) put(op + math.floor((to - here() - 8) / 4) % 0x1000000) end
  put(0xE92D4030)                                  -- push {r4, r5, lr}
  put(0xE1A04000)                                  -- mov r4, r0 (task)
  ldr(0xE59F0000, SAVE)
  put(branch(here(), NEW_SAVE))
  put(branch(here(), NOW))
  ldr(0xE59F1000, SAVE)
  put(0xE5810010)                                  -- str r0, [r1, #0x10] (day 1 is today, else the ending is due)
  local tab = #lits + 1
  ldr(0xE59F5000, 0)
  local loop = here()
  put(0xE4950004)                                  -- ldr r0, [r5], #4 (address, 0 ends)
  put(0xE3500000)                                  -- cmp r0, #0
  jump(0x0A000000, here() + 4 * 7)                 -- beq done
  put(0xE4952004)                                  -- ldr r2, [r5], #4 (count)
  put(0xE4951004)                                  -- ldr r1, [r5], #4 (byte)
  local fill = here()
  put(0xE4C01001)                                  -- strb r1, [r0], #1
  put(0xE2522001)                                  -- subs r2, r2, #1
  jump(0x1A000000, fill)                           -- bne fill
  jump(0xEA000000, loop)                           -- b loop
  ldr(0xE59F0000, event % 0x100000000)             -- done:
  put(0xE58400B0)                                  -- str r0, [r4, #0xb0] (event id)
  put(0xE1A00004)                                  -- mov r0, r4
  put(0xE3A01000 + state)                          -- mov r1, #state
  put(branch(here(), CHANGE_SCENE))
  put(0xE8BD8030)                                  -- pop {r4, r5, pc}
  lits[tab][3] = CAVE + 4 * (#w + #lits)
  for _, l in ipairs(lits) do
    w[l[1]] = l[2] + (here() - (CAVE + 4 * (l[1] - 1)) - 8)
    put(l[3])
  end
  for _, p in ipairs(pokes) do put(p[1]); put(p[2]); put(p[3]) end
  put(0)
  if here() > CAVE_END - 4 then error("warp.lua: too many pokes for the stub") end
  return w
end

local function patch(a, was, v)
  if memory.readdword(a) ~= was then error(string.format("warp.lua: code at %x is not the original", a)) end
  memory.writedword(a, v)
end

local function steps(a)                            -- a task's steps, "4.1.0"
  return string.format("%d.%d.%d", memory.readbyte(a + 0x4D), memory.readbyte(a + 0x4E), memory.readbyte(a + 0x4F))
end
local function at(a, want) return (steps(a) .. "."):sub(1, #want + 1) == want .. "." end

local function proven(t, p)                        -- does the scene's proof hold in this frame?
  if memory.readbyte(t + 0x4C) ~= p.state or p.step and not at(t, p.step) then return false end
  if p.event and memory.readdword(t + 0xB0) ~= p.event then return false end
  if p.class then
    local found = false
    for a, v in pairs(D.tree()) do found = found or v == p.class and (not p.cstep or at(a, p.cstep)) end
    if not found then return false end
  end
  for _, m in ipairs(p.mem or {}) do
    if memory.readbyte(m[1]) ~= m[2] then return false end
  end
  if p.script then
    local s = memory.readdword(D.game() + 0x48)
    if not D.ram(s) or memory.readbyte(s + 0x4C) ~= 2 or not D.ram(memory.readdword(s + 0x60)) then return false end
  end
  return true
end

if TEXTLOG then dofile(ROOT .. "tools/debug/textlog.lua") end  -- scene_states.py takes one script: --var TEXTLOG=1

local scene
if STATE then scene = { state = STATE, event = EVENT, pokes = POKES } end

local queued, last, seen, stop = false, nil, nil, nil
L.on_frame(function(n)
  if n == 1 and not STATE and SCENE and SCENE ~= "" then
    scene = dofile(ROOT .. "tools/debug/scenes.lua")(SCENE)
    if not scene then error("warp.lua: no scene " .. SCENE) end
  end
  if n == 1 and scene and not scene.boot then
    for a = CAVE, CAVE_END - 4, 4 do
      if memory.readdword(a) ~= 0 then error("warp.lua: the stub's space is in use") end
    end
    for i, v in ipairs(stub(scene.state, scene.event or -1, scene.pokes or {})) do
      memory.writedword(CAVE + 4 * (i - 1), v)
    end
    for _, p in ipairs(PATCHES) do patch(p[1], p[2], p[3]) end
    patch(HOOK, HOOK_WAS, branch(HOOK, CAVE))
  end
  local t = D.task()
  if not t then return end
  if scene and not seen then  -- Kumatan starts in normal play, not in the scene where she wakes up (1500 frames)
    local k = memory.readdword(KUMATAN)
    if D.ram(k) then memory.writedword(k + 0x7C, scene.wake or 0) end
  end
  -- a cold boot: 2.7 is the title's way in after the makers' logos, whose end is not always at the same frame
  local there = memory.readbyte(t + 0x4C) == (scene and scene.boot and 2 or scene and scene.state)
  if scene and not seen and there and (not scene.boot or memory.readbyte(t + 0x4D) == 7) then
    seen = n
    -- the game has two dice that start from the clock, xorshift (0x020406A4) and the C library's rand (0x02010DD0, her
    -- walks): always the same numbers in both, so a scene always goes the same way
    for i, v in ipairs({ 123456789, 362436069, 521288629, 88675123 }) do memory.writedword(0x218E1EC + 4 * (i - 1), v) end
    memory.writedword(0x208E9C4, 1)
    if scene.state ~= 4 and memory.readbyte(SAVE + 0xAC) == 0 then  -- a player's name, as long and wide as they get
      for i = 0, 11 do memory.writebyte(SAVE + 0xAC + i, i % 2 == 0 and 0x82 or 0x76) end
    end
    for _, r in ipairs(scene.ram or {}) do
      for i = 0, #r[2] / 2 - 1 do memory.writebyte(r[1] + i, tonumber(r[2]:sub(2 * i + 1, 2 * i + 2), 16)) end
    end
    L.log("WARP " .. (not STATE and SCENE or "state " .. scene.state) .. " frame " .. n)
  end
  for _, h in ipairs(seen and scene.hold or {}) do memory.writebyte(h[1], h[2]) end
  if scene and scene.proof then memory.writebyte(PROOF, seen and proven(t, scene.proof) and 1 or 0) end
  if seen and not queued and scene.route then  -- the scene's own touches, from the frame it opens
    queued, stop = true, n + 5
    for _, s in ipairs(scene.route) do L.press(s[2], s[1]); stop = stop + s[1] end
  end
  if SCENE_FLAG then
    local ok = (seen or not scene) and memory.readbyte(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
    if stop and n >= stop then L.stop() end        -- regen: the scene's state is saved here, not at --frames
  end
end)
