-- The scenes warp.lua can reach. Returns function(name) -> scene, or nil. The list to regenerate is scenes.tsv.
-- Any event script works by file name: "ev_rabi_a01". A scene is
--   state   the game's main state to enter (docs/re/engine.md, Scenes); boot = true: no warp, the route from power-on
--   event   event id for state 9
--   pokes   {address, count, byte} on top of the new save
--   ram     {address, hex} written when the state is entered: for what is too long for a poke
--   route   {frames, buttons} steps, played once the state is entered
--   proof   all must hold: state, step ("4" or "4.1": the scene task's steps), class (a live screen's vtable),
--           cstep (that screen's steps), script (the script player runs), event, mem ({address, byte})
local S = 0x218A284                                -- the save in RAM
local MENU, LIST, POPUP = 0x20B6E24, 0x20B4434, 0x20B40B0
local EXTRAS, ROLL = 0x20AE5E8, 0x20B6AE4
local ALBUM = 0x20B515C
local CAM, FILM = 0x2184CEC, S + 0x35              -- 1 in camera mode; photos left (24 in a new save)

local MONEY = { { S + 0x1C, 1, 0x3F }, { S + 0x1D, 1, 0x42 }, { S + 0x1E, 1, 0x0F } }  -- 999,999 yen
local function save(...)
  local out = {}
  for _, l in ipairs({ MONEY, ... }) do for _, p in ipairs(l) do out[#out + 1] = p end end
  return out
end
local SEEN = { { S + 0x3C, 0x35, 0xFF } }          -- every event seen
local ITEMS = { { S + 0xBC, 0x1D, 9 }, { S + 0x578, 0x24, 0xFF } }  -- 9 of each food, everything else owned
local TOOLS = { { S + 0x3F54, 1, 0 }, { S + 0x3F55, 1, 1 }, { S + 0x3F56, 1, 2 }, { S + 0x3F57, 1, 3 }, { S + 0x3F58, 1, 4 } }
local SPENT = { { S + 0x20, 1, 0x60 }, { S + 0x21, 1, 0xEA } }  -- 60,000 yen spent: all 21 gallery pictures
local FAME = { { S + 0x28, 1, 0x70 }, { S + 0x29, 1, 0x17 } }   -- popularity 6000: the ending
local FANS = { { S + 0x24, 1, 0x60 }, { S + 0x25, 1, 0xEA } }   -- 60000, the most: a full audience that shouts
local function flag(b) return { { S + 0x3F60, 1, b } } end      -- 4: lesson due, 8: show due, 0x80: ending seen
-- One photo in the album, as the game stored it after the scene "photo". The rest of its 0x198 bytes are 0, but for the 1.
local PICTURE = { { S + 0x59C, "0002040400000000aa21bf32ab010a00120000000404ff04ffffff04040404040404ffffffffff0404ffff01d6000000"
  .. "de000000f2000000060100001a01000000000000fb002800d8003b00010500000000000000000000000000000000000000000000"
  .. "0000d2012e00ffff000003050b060000000000000000000000000000000000000000000000000000ffff00000000ff" },
  { S + 0x628, "ffff00000000ff" }, { S + 0x64A, "ffff00000000ff" }, { S + 0x66C, "ffff00000000ff" }, { S + 0x732, "01" } }
local FULL = save(SEEN, ITEMS)
local DONE = save(SEEN, ITEMS, SPENT, FAME, flag(0x80))

local function join(...)
  local out = {}
  for _, l in ipairs({ ... }) do for _, s in ipairs(l) do out[#out + 1] = s end end
  return out
end
local function T(x, y, wait) return { { 6, "t" .. x .. "," .. y }, { wait or 160, "-" } } end
local OK = T(50, 164)                              -- the left button of every list
local ROW2, ROW3 = T(128, 74, 20), T(128, 120, 20) -- the cursor starts on row 1
local W = function(n) return { { n, "-" } } end
local CAMERA = join(W(400), T(236, 22, 200))       -- she leaves the room at about 650, with the buttons off
local PHOTO = join(CAMERA, { { 6, "l" }, { 200, "-" } })
local BOOT = { { 900, "-" }, { 6, "t128,96" }, { 250, "-" } }

local scenes = {
  -- start-up and new game
  title = { boot = true, route = BOOT, proof = { state = 2, step = "11" } },
  file = { state = 3, route = W(120), proof = { state = 3, class = 0x20ACEA0 } },
  name = { state = 4, route = W(120), proof = { state = 4, step = "0", class = 0x20AEBF0 } },
  -- the other pages of the keyboard: "KeepAb" on the small letters; the hiragana behind the あ key
  name_typed = { state = 4, proof = { state = 4, step = "0", class = 0x20AEBF0 },
    route = join(W(200), T(222, 119, 30), T(222, 119, 30), T(72, 87, 30), T(54, 87, 40), T(84, 87, 40)) },
  name_kana = { state = 4, route = join(W(200), T(30, 72, 60)), proof = { state = 4, step = "0", class = 0x20AEBF0 } },
  profile = { state = 4, route = join(W(200), OK), proof = { state = 4, step = "1", class = 0x20B3DE0 } },
  options = { state = 4, route = join(W(200), OK, OK), proof = { state = 4, step = "2", class = 0x20ACFB8 } },
  -- the zoo map and the room
  wake = { state = 5, wake = 1, route = W(120), proof = { state = 5, class = MENU } },
  menu = { state = 5, pokes = FULL, route = W(620), proof = { state = 5, class = MENU } },
  touch = { state = 6, pokes = FULL, route = W(620), proof = { state = 6, step = "4", mem = { { CAM, 0 } } } },
  camera = { state = 6, pokes = FULL, route = CAMERA, proof = { state = 6, step = "4", mem = { { CAM, 1 }, { FILM, 24 } } } },
  photo = { state = 6, pokes = FULL, route = PHOTO, proof = { state = 6, step = "4", mem = { { CAM, 1 }, { FILM, 23 } } } },
  -- items
  item = { state = 7, pokes = FULL, route = W(120), proof = { state = 7, step = "0", class = 0x20B51E0 } },
  item_furniture = { state = 7, pokes = FULL, route = join(W(200), T(70, 64)), proof = { state = 7, step = "1", class = LIST } },
  item_toys = { state = 7, pokes = FULL, route = join(W(200), T(70, 96)), proof = { state = 7, step = "2", class = LIST } },
  item_food = { state = 7, pokes = FULL, route = join(W(200), T(70, 128)), proof = { state = 7, step = "3", class = LIST } },
  item_reform = { state = 7, pokes = FULL, route = join(W(200), T(176, 64)), proof = { state = 7, step = "4", class = LIST } },
  item_change = { state = 7, pokes = FULL, route = join(W(200), T(176, 96)), proof = { state = 7, step = "5", class = LIST } },
  item_chairs = { state = 7, pokes = FULL, route = join(W(200), T(70, 64), OK), proof = { state = 7, step = "1.1", class = LIST } },
  item_music = { state = 7, pokes = FULL, route = join(W(200), T(176, 96), OK), proof = { state = 7, step = "5.1", class = LIST } },
  item_info = { state = 7, pokes = FULL, route = join(W(200), T(70, 128), OK), proof = { state = 7, step = "3.2", class = 0x20B3EA0 } },
  -- the shop
  shop = { state = 8, pokes = MONEY, route = W(400), proof = { state = 8, step = "3", class = 0x20B5E24 } },
  shop_buy = { state = 8, pokes = MONEY, route = join(W(400), T(70, 64, 200)), proof = { state = 8, step = "4.0", class = 0x20B3F50 } },
  shop_list = { state = 8, pokes = MONEY, route = join(W(400), T(70, 64, 200), T(72, 48)), proof = { state = 8, step = "4.1", class = LIST } },
  shop_sublist = { state = 8, pokes = MONEY, route = join(W(400), T(70, 64, 200), T(72, 48), OK), proof = { state = 8, step = "4.1.1", class = LIST } },
  shop_sold_out = { state = 8, pokes = FULL, route = join(W(800),T(70, 64, 200), T(72, 48)), proof = { state = 8, step = "4.1", class = LIST } },
  shop_info = { state = 8, pokes = MONEY, route = join(W(400), T(70, 64, 200), T(72, 48), OK, OK), proof = { state = 8, class = 0x20B5EA8 } },
  shop_sell = { state = 8, pokes = MONEY, route = join(W(400), T(176, 64, 200)), proof = { state = 8, step = "5", class = LIST } },
  shop_sell_all = { state = 8, pokes = MONEY, ram = PICTURE, route = join(W(400), T(176, 64, 200), OK, W(200)), proof = { state = 8, step = "5" } },
  shop_sell_photo = { state = 8, pokes = MONEY, ram = PICTURE, route = join(W(400), T(176, 64, 200), ROW2, OK, W(200)), proof = { state = 8, step = "5" } },
  shop_talk = { state = 8, pokes = FULL, route = join(W(800), T(70, 96, 300)), proof = { state = 8, step = "6", script = true } },  -- needs events seen, else there is no talk
  shop_help = { state = 8, pokes = MONEY, route = join(W(400), T(176, 96, 200)), proof = { state = 8, step = "7", class = LIST } },
  shop_help_text = { state = 8, pokes = MONEY, route = join(W(400), T(176, 96, 200), OK, W(100)), proof = { state = 8, step = "7.1", script = true } },
  -- saving and the album
  save = { state = 10, pokes = FULL, route = W(160), proof = { state = 10, class = POPUP } },
  save_done = { state = 10, pokes = FULL, route = join(W(200), T(70, 164, 220)), proof = { state = 10, class = 0x20AEBAC } },
  save_quit = { state = 10, pokes = FULL, route = join(W(200), T(70, 164, 400)), proof = { state = 10, step = "2", class = 0x20B4148 } },
  album = { state = 14, pokes = FULL, route = W(160), proof = { state = 14, class = ALBUM } },
  -- by the main menu, else the album makes its list before the photo is there
  album_photo = { state = 5, pokes = FULL, ram = PICTURE, route = join(W(620), T(36, 140, 560)), proof = { state = 14, class = ALBUM } },
  album_open = { state = 5, pokes = FULL, ram = PICTURE, route = join(W(620), T(36, 140, 560), OK, W(200)), proof = { state = 14, class = ALBUM } },
  -- lessons and shows
  lesson_menu = { state = 11, pokes = FULL, route = W(160), proof = { state = 11, step = "0", class = 0x20B3FD0 } },
  lesson_tools = { state = 11, pokes = FULL, route = join(W(200), T(130, 64)), proof = { state = 11, step = "1", class = LIST } },
  lesson_remove = { state = 11, pokes = FULL, route = join(W(200), T(130, 64), OK), proof = { state = 11, step = "1.2", class = 0x20B41E0 } },
  show_tools = { state = 11, pokes = FULL, route = join(W(200), T(130, 96)), proof = { state = 11, step = "2", class = LIST } },
  show_pick = { state = 11, pokes = FULL, route = join(W(200), T(130, 96), OK), proof = { state = 11, step = "2.1", class = LIST } },
  lesson = { state = 5, pokes = save(SEEN, ITEMS, TOOLS, flag(4)), route = W(1900), proof = { state = 12, step = "8" } },
  show = { state = 5, pokes = save(SEEN, ITEMS, TOOLS, flag(8)), route = W(1900), proof = { state = 13, step = "8" } },
  show_crowd = { state = 5, pokes = save(SEEN, ITEMS, TOOLS, FANS, flag(8)), route = W(2400), proof = { state = 13, step = "8" } },
  -- extras: films, dramas, gallery
  extras = { state = 15, pokes = DONE, route = W(160), proof = { state = 15, class = LIST } },
  films = { state = 15, pokes = DONE, route = join(W(200), OK), proof = { state = 15, class = EXTRAS, cstep = "2.1" } },
  opening = { state = 15, pokes = DONE, route = join(W(200), OK, OK, W(1500)), proof = { state = 15, class = EXTRAS, cstep = "8" } },
  staff_roll = { state = 15, pokes = DONE, route = join(W(200), OK, ROW2, OK, W(400)), proof = { state = 15, class = ROLL, cstep = "4" } },
  dramas = { state = 15, pokes = DONE, route = join(W(200), ROW2, OK), proof = { state = 15, class = EXTRAS, cstep = "3.1" } },
  drama_list = { state = 15, pokes = DONE, route = join(W(200), ROW2, OK, ROW2, OK), proof = { state = 15, class = EXTRAS, cstep = "4" } },
  drama_play = { state = 15, pokes = DONE, route = join(W(200), ROW2, OK, ROW2, OK, OK, W(200)), proof = { state = 15, script = true } },
  gallery = { state = 15, pokes = DONE, route = join(W(200), ROW3, OK), proof = { state = 15, class = EXTRAS, cstep = "5.2" } },
  gallery_picture = { state = 15, pokes = DONE, route = join(W(200), ROW3, OK, OK), proof = { state = 15, class = EXTRAS, cstep = "6.7" } },
  -- the ending, entered as the game does (popularity 5000 or more)
  ending = { state = 16, pokes = save(FAME), route = W(500), proof = { state = 16, class = ROLL, cstep = "4" } },
}

local FAMILIES, STARTS = 0x2087CF4, 0x2087D28      -- arm9 tables, tools/events.py
local function event(name)                         -- "ev_rabi_a01" -> event id
  local fam, letter, num = name:match("^ev_(%l+)_(%l)(%d%d)$")
  if not fam then return nil end
  for f = 0, 9 do
    local s = ""
    for i = 0, 3 do s = s .. string.char(memory.readbyte(FAMILIES + 5 * f + i)) end
    if s:lower() == fam then
      return memory.readword(STARTS + 52 * f + 2 * (letter:byte() - 97)) + tonumber(num) - 1
    end
  end
end

return function(name)
  if scenes[name] then return scenes[name] end
  local id = event(name)
  if id then return { state = 9, event = id, route = W(300), proof = { state = 9, script = true, event = id } } end
end
