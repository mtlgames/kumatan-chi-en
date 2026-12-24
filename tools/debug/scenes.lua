-- The scenes warp.lua can reach. Returns function(name) -> scene, or nil. The list to regenerate is scenes.tsv.
-- Any event script works by file name: "ev_rabi_a01". A scene is
--   state   the game's main state to enter (docs/re/engine.md, Scenes); boot = true: no warp, the route from power-on
--   event   event id for state 9
--   pokes   {address, count, byte} on top of the new save
--   ram     {address, hex} written when the state is entered: for what is too long for a poke
--   hold    {address, byte} written on every frame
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
local BOOT = { { 100, "-" }, { 6, "t128,96" }, { 300, "-" } }  -- the first touch only ends the parade before the logo
local FILES = join(BOOT, T(128, 96, 300))         -- the second one opens the list of save files
local SAVED = join(FILES, T(50, 164, 400))  -- a cold boot with a save: the menu of that file
local DOWN = { { 6, "down" }, { 20, "-" } }
local function TAPS(n, x, y)                      -- the same touch n times: goes on through every question
  local out = {}
  for _ = 1, n do out = join(out, T(x, y, 150)) end
  return out
end
local function SHOP(x, y)                          -- one kind of goods: down its list, then buy the thing and go on
  return { state = 8, pokes = MONEY, route = join(W(400), T(70, 64, 200), T(x, y), W(100), DOWN, DOWN, DOWN, W(60),
    TAPS(6, 50, 157)), proof = {} }                -- y 157 is on "OK" of the lists and on "Buy", which stands higher
end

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
  -- the room with the redrawn pieces: toilet door WC, TV, crate of ORANGES (the shabby table), and the bear with its sign
  flow_room = { state = 6, pokes = save(SEEN, ITEMS, { { S + 0x83, 1, 1 }, { S + 0x8A, 1, 0 }, { S + 0x92, 1, 5 } }), proof = {},
    route = join(W(400), T(236, 22, 200), { { 300, "left" }, { 60, "-" }, { 300, "right" }, { 60, "-" }, { 300, "right" }, { 60, "-" }, { 300, "right" }, { 60, "-" } }) },
  flow_photo = { state = 6, pokes = FULL, route = join(PHOTO, W(400)), proof = {} },  -- with the note on the photo's quality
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
  -- flows for tools/tour.py, played on past the screen they start from (tools/debug/flows.tsv)
  flow_new_game = { state = 4, route = join(W(200), OK, OK, OK, TAPS(14, 128, 100)), proof = {} },
  flow_new_edit = { state = 4, route = join(W(200), OK, T(64, 128, 40), T(160, 48, 40), T(208, 128, 40), T(208, 128, 60), OK,  -- a day of two digits
    T(64, 48, 60), T(188, 48, 60), W(60), T(192, 164, 200)), proof = {} },
  flow_furniture = { state = 7, pokes = FULL, route = join(W(200), T(70, 64), TAPS(7, 50, 164)), proof = {} },
  flow_bed = { state = 7, pokes = FULL, route = join(W(200), T(70, 64), DOWN, DOWN, DOWN, DOWN, DOWN, DOWN, DOWN, DOWN, DOWN, W(60),
    OK, OK, W(100)), proof = {} },  -- the bed in use can't be removed
  flow_toys = { state = 7,pokes = FULL, route = join(W(200), T(70, 96), TAPS(7, 50, 164)), proof = {} },
  flow_food = { state = 7, pokes = FULL, route = join(W(200), T(70, 128), TAPS(7, 50, 164)), proof = {} },
  flow_reform = { state = 7, pokes = FULL, route = join(W(200), T(176, 64), DOWN, TAPS(7, 50, 164)), proof = {} },
  flow_music = { state = 7, pokes = FULL, route = join(W(200), T(176, 96), TAPS(6, 50, 164)), proof = {} },
  flow_hair = { state = 7, pokes = FULL, route = join(W(200), T(176, 96), ROW2, TAPS(6, 50, 164)), proof = {} },
  flow_eyes = { state = 7, pokes = FULL, route = join(W(200), T(176, 96), DOWN, DOWN, TAPS(6, 50, 164)), proof = {} },
  flow_clothes = { state = 7, pokes = FULL, route = join(W(200), T(176, 96), DOWN, DOWN, DOWN, TAPS(6, 50, 164)), proof = {} },
  flow_skin = { state = 7, pokes = FULL, route = join(W(200), T(176, 96), DOWN, DOWN, DOWN, DOWN, TAPS(6, 50, 164)), proof = {} },
  flow_buy = SHOP(72, 48), flow_buy_reform = SHOP(176, 48), flow_buy_toys = SHOP(72, 80), flow_buy_items = SHOP(176, 80),
  flow_buy_food = SHOP(72, 112), flow_buy_props = SHOP(176, 112),
  flow_dramas = { state = 15, pokes = DONE, route = join(W(200), ROW2, OK, W(40), DOWN, DOWN, DOWN, W(60), DOWN, DOWN, DOWN, W(60),
    OK, W(40), DOWN, DOWN, DOWN, W(60), DOWN, DOWN, DOWN, W(60), OK, W(300)), proof = {} },
  -- save, "No" to the title screen, and save again from the main menu: now a file is there
  flow_save_again = { state = 10, pokes = FULL, route = join(W(200), T(70, 164, 400), T(176, 164, 700), T(55, 40, 500), T(70, 164, 400)), proof = {} },
  flow_save_error = { state = 10, pokes = FULL, hold = { { 0x218E2B0, 2 } }, route = join(W(200), T(70, 164, 500)), proof = {} },
  flow_sell = { state = 8, pokes = MONEY, ram = PICTURE, route = join(W(400), T(176, 64, 200), ROW2, TAPS(7, 50, 164)), proof = {} },
  flow_sell_all = { state = 8, pokes = MONEY, ram = PICTURE, route = join(W(400), T(176, 64, 200), TAPS(7, 50, 164)), proof = {} },
  flow_lesson_tools = { state = 11, pokes = FULL, route = join(W(200), T(130, 64), TAPS(7, 50, 164)), proof = {} },
  flow_show_tools = { state = 11, pokes = FULL, route = join(W(200), T(130, 96), TAPS(7, 50, 164)), proof = {} },
  flow_album = { state = 5, pokes = FULL, ram = PICTURE, route = join(W(620), T(36, 140, 560), { { 6, "x" }, { 160, "-" } }, OK,
    W(200), { { 6, "a" }, { 160, "-" }, { 6, "b" }, { 160, "-" } }), proof = {} },
  flow_quit = { state = 10, pokes = FULL, route = join(W(200), T(70, 164, 400), T(70, 164, 400)), proof = {} },
  flow_lesson = { state = 5, pokes = save(SEEN, ITEMS, TOOLS, flag(4)), route = W(4500), proof = {} },
  flow_show = { state = 5, pokes = save(SEEN, ITEMS, TOOLS, FANS, flag(8)), route = W(5000), proof = {} },
  flow_ending = { state = 16, pokes = save(FAME), route = join(W(9400), { { 6, "a" }, { 600, "-" } }, T(70, 164, 500)), proof = {} },  -- "The End" waits for a button, no touch
  flow_ending_low = { state = 16, pokes = MONEY, route = join(W(400), TAPS(4, 70, 164)), proof = {} },
  -- from a save (work/saves/base.dsv, made by the scene save_done): boot, choose the file, then its menu
  saved_file = { boot = true, route = FILES, proof = {} },
  saved_play = { boot = true, route = join(SAVED, OK, W(900)), proof = {} },
  saved_options = { boot = true, route = join(SAVED, DOWN, OK, W(100), OK, W(100)), proof = {} },
  saved_delete = { boot = true, route = join(SAVED, DOWN, DOWN, DOWN, W(60), OK, W(100), T(70, 164, 500)), proof = {} },
  saved_clock = { boot = true, hold = { { S + 0x3F63, 0 } }, route = join(SAVED, W(100)), proof = {} },  -- the flag "the clock is right"
  -- the ending, entered as the game does (popularity 5000 or more)
  ending = { state = 16, pokes = save(FAME), route = W(500), proof = { state = 16, class = ROLL, cstep = "4" } },
}

local MOST = { { S + 0xBC, 0x1D, 99 } }            -- 99 of each food
local ALONG = join(DOWN, DOWN, DOWN, W(60), DOWN, DOWN, DOWN, W(60), DOWN, DOWN, DOWN, W(60), DOWN, DOWN, DOWN, W(60))  -- 12 rows down
local function PICTURE_OF(n)                       -- picture n of the gallery: small, large, its right half
  local r = join(W(200), ROW3, OK, W(100))
  for _ = 2, n do r = join(r, DOWN) end
  return { state = 15, pokes = DONE, proof = {}, route = join(r, W(60), OK, W(200), { { 6, "A" }, { 200, "-" }, { 100, "left" }, { 100, "-" } }) }
end
local more = {
  -- the largest numbers: 99 of every food, in the list and in the shop
  flow_most_food = { state = 7, pokes = save(SEEN, ITEMS, MOST), route = join(W(200), T(70, 128), ALONG, ALONG, OK, W(100)), proof = {} },
  flow_most_shop = { state = 8, pokes = save(SEEN, ITEMS, MOST), route = join(W(800), T(70, 64, 200), T(72, 112), W(100), OK, W(100), OK, W(200)), proof = {} },
  -- every list from its start to its end
  flow_reform_list = { state = 7, pokes = FULL, route = join(W(200), T(176, 64), ALONG, ALONG), proof = {} },
  flow_toys_list = { state = 7, pokes = FULL, route = join(W(200), T(70, 96), OK, ALONG, ALONG), proof = {} },
  flow_chairs_list = { state = 7, pokes = FULL, route = join(W(200), T(70, 64), ALONG, ALONG, OK, ALONG), proof = {} },
  flow_props_list = { state = 11, pokes = FULL, route = join(W(200), T(130, 96), OK, ALONG, ALONG, ALONG), proof = {} },
  -- the playground with the stuffed bear and its sign: with these dice she goes there first
  flow_yard = { state = 6, pokes = save(SEEN, ITEMS, { { S + 0x92, 2, 5 } }), ram = { { 0x208E9C4, "02000000" } }, proof = {},
    route = join(W(1700), T(236, 22, 200), { { 300, "left" }, { 100, "-" }, { 300, "right" }, { 100, "-" }, { 300, "right" }, { 100, "-" } }) },
  -- an item with a text of three lines (boxview.lua)
  item_info3 = { state = 7, pokes = FULL, route = join(W(200), T(70, 128), DOWN, OK), proof = {} },
  -- the gallery pictures with redrawn signs, and its last one
  flow_picture_5 = PICTURE_OF(5),
  flow_picture_7 = PICTURE_OF(7),
  flow_picture_14 = PICTURE_OF(14),
  flow_picture_21 = PICTURE_OF(21),
}
for name, scene in pairs(more) do scenes[name] = scene end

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
