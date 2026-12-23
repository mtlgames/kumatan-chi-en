# Graphics

`tools/gfx.py all work/gfx` draws every file below. **Verified:** the drawings match the title, the logos, the name
entry and the menu buttons seen in the emulator.

## Formats

`tools/nitro.py` reads and writes all of these (`.pixels()`, `.set_pixels()`, `.save()`); every file round-trips byte for
byte (**verified**, `tests/test_build.py`). Only `.mbs`, `.NANR`, `.mods` and `.sdat` go into the build untouched.

- **Backgrounds and sprites:** standard Nitro files. A screen (`.NSCR`) uses the tiles and palette whose name it
  starts with. Exceptions: `road_bg_1a` and `ground_bg_1a` use palette `road_bg_a` / `ground_bg_a`; the `gui_cell_*`
  banks share the palettes `gui_cell01a`-`d`. Scenery comes in four times of day, `a`-`d`: a sign must be redrawn in
  every variant (separate tiles and palettes).
- **Big gallery pictures** (512x384): screens `a`, `b`, `c` are three strips; each uses the next 0x8000 bytes of tiles
  (4 bpp). `gallery_NN_s` is a separate small copy of the same picture.
- **`.ftx` textures:** `FTEX`, header size at 0x08, entry count at 0x0C, then 0x30-byte entries from 0x20 (32-byte
  name, offset 0, size). Each entry's data follows as `FTX0`, size, header size 0x40. Entry 0 is the `.TIB`: `BIT@`,
  count, `TEXTURES`, then per texture width, height (u16), 1 (u32), `PALETTES` and 16 colours. The other entries are
  raw 4 bpp pixels, low nibble first. Data is padded to 64 bytes: the entry in the index holds the real size, the
  `FTX0` header the padded one.
- **`.mbs`** (`FMBS`): cuts the textures into parts and animates them. Not decoded; redraw inside each part's rectangle
  and it is not needed.

## Survey: every piece of Japanese drawn as graphics

From looking at every screen, cell bank, gallery picture and texture (331) at native size, plus the opening movie in
the emulator. `Todo` = redraw in phase 6.

| Id | Files | Japanese | Where | Plan |
|---|---|---|---|---|
| logo | `title01_mone.ftx` `gui_cell_parts01.NCGR` `gui_01.ftx` | くまたんち (large with loose letters; small on menus; small in the photo mode) | title, menus | Todo: "Kumatanchi", the name used in English sources |
| maker | `logo01_mone.ftx` | アシナガおじさん (with a tiny signature) | start-up logos | Todo: "Ashinaga Ojisan" |
| touch | `gui_cell_title01.NCGR` | 画面をタッチしてね！ | title, bottom screen | Todo |
| sign-title | `title_bg01.NCGR` `gui_cell_title01.NCGR` | にぎわい動物園 | title | Todo: zoo name |
| sign-map | `gui_cell_map01.NCGR` | にぎわい動物園 | map | Todo |
| sign-gate | `nigi_bg01a.NCGR` `nigi_bg01b.NCGR` `nigi_bg01c.NCGR` `nigi_bg01d.NCGR` | にぎわい動物園 | gate scenes | Todo x4 |
| sign-shop | `rabi_bg01a.NCGR` `rabi_bg01b.NCGR` `rabi_bg01c.NCGR` `rabi_bg01d.NCGR` | にぎわいど... (cut off) | Rabitan's house, stall behind | Todo x4 |
| sign-old | `boro_bg01a.NCGR` `boro_bg01b.NCGR` `boro_bg01c.NCGR` `boro_bg01d.NCGR` | おんぼろ どうぶつえん; notice 改装工事のお知らせ; opening hours 入園時間 | old zoo gate | Todo x4 |
| sign-monkey | `saru_bg01a.NCGR` `saru_bg01b.NCGR` `saru_bg01c.NCGR` `saru_bg01d.NCGR` | さるやま (carved) | monkey mountain | Todo x4 |
| junk-room | `saru_bg02.NCGR` | 生ビール, 猿 (jar), みかん (box) | Sarujii's room | Todo |
| gallery-flag | `gallery_01.NCGR` `gallery_01_s.NCGR` | 氷 (shaved-ice flag) | gallery 1 | Keep: a pictogram inside an artist's picture |
| gallery-badge | `gallery_05.NCGR` `gallery_05_s.NCGR` | すもも (name badge) | gallery 5 | Todo |
| gallery-sign1 | `gallery_07.NCGR` `gallery_07_s.NCGR` | にぎわい動物園 | gallery 7 | Todo |
| gallery-sign2 | `gallery_14.NCGR` `gallery_14_s.NCGR` | にぎ... (cut off) | gallery 14 | Todo |
| menu | `gui_cell_mainmenu01.NCGR` | セーブ, アルバム, お買い物, おけいこ, ふれあう; アルバム on the book | main menu, 5 sizes each | Todo |
| drama | `gui_cell_drama01.NCGR` | プロローグ, エピローグ, くまたんと (らびたん, ねこくん, とらのおねえさん, うしのおねえさん, さるじぃ), さるじぃとちび＆ちょび, まぐろうのビデオレター, くまたん, すもも | drama list | Todo |
| profile | `gui_cell_parts01.NCGR` | 名前, 性別, 利き手, たん生日, 称号 | profile (cell 7) | Todo |
| status | `gui_cell_parts01.NCGR` | 今の気分, 空腹度, 飼育員さん | status (cell 5) | Todo |
| done | `gui_cell_parts01.NCGR` | 購入 売却 設置 撤去 交換 変更 消去 セーブ 登録 外 + しました | result banners (cells 22-71, 5 sizes each) | Todo |
| tags | `gui_cell_parts01.NCGR` | 売り切れ, 設置中, 使用中, コンプリート！, フリープレイ！, おけいこ, くまたんショー, キープ, 貧乏, 洋風, 和風, ファンシー, 高級, 民族, 未来, 所持数 | item tags (cells 72-89) | Todo |
| moods | `gui_cell_parts01.NCGR` | うれしい, たのしい, かなしい, やるきなし, いかり, びみょう, いっぱい, まんぞく, ふつう, すいた…, はらぺこ, とてもすき, すき, まぁまぁ, きらい, だいきらい, なまいき, どんぞこ | status values (cells 90-107) | Todo |
| units | `gui_cell_parts01.NCGR` | 円 | price (cell 119) | Todo |
| buttons | `gui_cell_parts01.NCGR` | 買う, 写真を売る, 話をする, やめる, 戻る, キャンセル, 決定, 購入, 設置, 撤去, 変更, 家具, 遊具, リフォーム, アイテム, 食べ物, 飲み物, 写真, 過去リスト, おけいこ, くまたんショー, はい, いいえ, おけいこ道具, チュートリアル, イメチェン, 登録 | buttons (cells 135-377, 9 cells each: 5 sizes, 4 states) | Todo |
| keyboard | `gui_cell_panel01.NCGR` | kana pages; かな, カナ, 大, 小, 小字; 月, 日, 性別, たん生日, ドラマ画面, オーディオ | name entry, options (cells 0-5) | Todo: open on the A-Z page |
| photo | `gui_01.ftx` | キープ, 移動, フレーミング, なでなで, でこぴん, 解除, 撮影, 残り, 枚, チャンス, シャッター, ボタンで | touch and photo mode | Todo |
| bear | `ath05.ftx` | 熊注意 | playground: the stuffed bear's sign | Todo |
| toilet | `obj_010b.ftx` `k_obj_010a.ftx` | かわや | Japanese-style toilet door | Todo |
| box | `obj_140e.ftx` | みかん (upside down) | shabby table | Todo |
| tv | `k_obj_080a.ftx` | 人生..., ライフ... (small letters unreadable) | programme shown on the TVs | Todo |
| movie | `op.mods` | see below | opening movie | Todo: method open |

The buttons, tags and result banners are flat pictures in `gui_cell_parts01`, cut into cells that share tiles between
the sizes (**guess**: check before drawing).

Looked at and left out: unreadable squiggles (book spines `obj_110*`, item box labels, film, ticket, Sumomo's badge on
her sprite, weather map on the TV), labels already in English (SHOPPING, STATUS, TOILET, MILK, Beer, CHARGE...), and
the texture inside `test.ftx`.

## Opening movie

`op.mods` is a Mobiclip video (SDK V1.0.2) on the top screen; frames counted from a cold boot with no input. After it
the title comes back, so it also plays unasked.

| Frame | Caption |
|---|---|
| 1650 | くまたん, CV 留桜良姫 |
| 1980 | さるじぃ, CV チャオ佐々木 |
| 2310 | ねこくん, CV 留桜良姫 |
| 2640 | うしのおねえさん, CV 坂上なち |
| 2970 | とらのおねえさん, CV 留桜良姫 |
| 3300 | らびたん, CV u!-a |
| 3630 | すもも, CV u!-a |
| 3740 | 園長, with a CV line |
| 3960 | まぐろう, CV 紫季伊冬那 |
| 4070 | ちび＆ちょび, with a CV line |
| 5060 | オープニングテーマ おいでよ くまたんち; 作詞 留桜良姫; 作・編曲 阿部公弘; 歌 留桜良姫 |
| 5170 | サウンド制作 ベイシスケイプ |
| 5390 | ムービー制作 シガタケ |
| 5500 | プロデューサー 高垣信宏 |
| 5720 | 開発 ヴァニラウェア, アシナガおじさん; 制作 ディンプル |

Names read from small captions: check them against the staff roll text in arm9 (020B59B0 on) before use.
The captions are part of the picture. Options for phase 6: re-encode the video, or draw English captions as sprites
over it. The bottom screen shows a still picture during the movie, so English captions could also go there.
