"""engine.py: what English needs from the game: a proportional font, room for longer text, faster typing.

build.py calls patch() and font() for the real build only; the identity tests build without them. Addresses and reasons
are in docs/re/engine.md (The English engine).

- One-byte codes, and the full-width digits and letters the game makes itself (numbers, the player's name), move the
  pen by the glyph's own width. All other characters keep their 13 px, so Japanese text looks as before.
- The windows' text goes to BUFFERS, 256 bytes for each of the 7 windows, not the 100 bytes inside the object.
- A new block of memory, NEW, holds the buffers, the code below and the strings that outgrew their place in arm9."""
import functools
import re
import struct
from pathlib import Path

import keystone

import captions

BASE = 0x02000000
NEW = 0x0218E720          # end of the BSS, where the heap started
BUFFERS = 0x0218E800      # window n's text is at BUFFERS + 256 n
CODE = BUFFERS + 7 * 256
TEXT_MAX = 255            # bytes in one window
PARAMS = 0x02000BA0       # autoload list start and end, autoload data, BSS start and end
ARENA_LO = 0x02005648     # literal of OS_GetInitArenaLo: where the heap starts
POOL_MAX = 0x30000        # the heap loses this much at most; every scene still ran with it (docs/re/engine.md)

CELL = 13                 # px a full-width character takes, and the unit of all box widths
SPACE = 3                 # width of the blank; every character adds 1 px after it
SIGNS = Path(__file__).resolve().parents[1] / "fonts" / "signs.txt"

# One-byte codes for what cp932 has no one-byte code for. 0A is the line break.
PADS = {32: 0x06, 16: 0x05, 8: 0x04, 4: 0x03, 2: 0x02, 1: 0x01}   # {px moved: code}: blanks to centre a line
KERN = "I-", "-I", "'!"      # one blank pixel more between these: "I-I" read as an H, "listenin'!" as a quotation mark
CODES = {"—": 0x0E, "…": 0x0F, "é": 0x10, "♥": 0x11, "♪": 0x12, "■": 0x13, "×": 0x14, "○": 0x15}
COPIED = {"♪": "♪", "■": "■", "×": "×", "○": "○"}                 # drawn as in the game's font (■ is a paw)
APART = {"♪": 2, "○": 1}  # blank columns more on the left: the note's thick head looks stuck to the letter before it

ASM = """
; Text buffer of window r4 in ip. The byte at +70 still says whether there is a text: many places clear it.
buffer:
    ldrb ip, [r4, #0x70]
    cmp ip, #0
    addeq ip, r4, #0x70
    bxeq lr
    ldr ip, [r4, #0x64]
    lsl ip, ip, #8
    add ip, ip, #0x2180000
    add ip, ip, #0xE800
    bx lr
buffer_r0:
    push {r4, lr}
    bl buffer
    mov r0, ip
    pop {r4, pc}
buffer_r3:
    push {r4, lr}
    bl buffer
    mov r3, ip
    pop {r4, pc}
buffer_fp:
    push {r4, lr}
    bl buffer
    mov fp, ip
    pop {r4, pc}

; open(): r6 window, r5 = r1 the text, not empty
copy_text:
    push {r4, lr}
    ldrb ip, [r5]
    strb ip, [r6, #0x70]
    mov r4, r6
    bl buffer
    mov r0, ip
    bl #STRCPY
    pop {r4, pc}

; measuring: character r6, glyph width r3, FINF r2. r0 = the step, r3 = height of the first line, flags of r6 == 0A
measure_step:
    cmp r6, #0x100
    blo measure_own
    sub ip, r6, #0x8200
    sub ip, ip, #0x4F
    cmp ip, #0x4B
    bls measure_own
    ldrsb r0, [r2, #6]
    b measure_end
measure_own:
    mov r0, r3
measure_end:
    mov r3, #12
    cmp r6, #0xA
    bx lr

; drawing: character r4, glyph width r0, FINF r1. r7 = the step, flags of r4 == 0A
draw_step:
    cmp r4, #0x100
    blo draw_own
    sub ip, r4, #0x8200
    sub ip, ip, #0x4F
    cmp ip, #0x4B
    bls draw_own
    ldrsb r7, [r1, #6]
    b draw_end
draw_own:
    mov r7, r0
draw_end:
    cmp r4, #0xA
    bx lr

; r2 = x of the glyph from r0: full-width ones sit 1 px to the left; flags of r2 for the clamp to 0
draw_x:
    mov r2, r0
    cmp r7, #12
    subeq r2, r0, #1
    cmp r2, #0
    bx lr

; r0 = cells the width r0 needs (r1 px each), rounded up instead of down
cells:
    add r0, r0, r1
    sub r0, r0, #1
    b #DIVIDE

; layout: window r7, flags r3, cells of the box r6; adds to r4 what centres the text in its box, in pixels.
; Only plain fields (no bubble, align 0) stay left-aligned. Bubbles are an odd number of cells wide.
centre:
    ldr r0, [r7, #0xDC]
    cmp r0, #0
    tsteq r3, #0x100
    tsteq r3, #2
    bxeq lr
    tst r3, #2
    orrne r6, r6, #1
    ldrb r1, [sp, #1]
    mul r0, r6, r1
    ldrb r1, [r7, #0xEE]
    sub r0, r0, r1
    add r0, r0, r0, lsr #31
    add r4, r4, r0, asr #1
    bx lr

; what an audience shout (r0) needs, as the byte length of full-width text: the game halves it to choose the bubble.
; The width stays at SHOUT_PX for shout_x.
shout_size:
    push {r4, lr}
    sub sp, sp, #8
    mov r3, r0
    ldr r1, [pc, #GAME]
    ldr r1, [r1, #0x10]
    ldr r1, [r1, #0xC4]
    str r1, [sp]
    ldr r4, [pc, #WINDOW]
    mov r0, r4
    add r1, r4, #0xEE
    add r2, r4, #0xEF
    bl #MEASURE
    ldrb r0, [r4, #0xEE]
    mov r1, #13
    bl cells
    lsl r0, r0, #1
    add sp, sp, #8
    pop {r4, pc}
; r6 = where the text starts in the shout's window of 12 cells; then the instruction this replaces
shout_x:
    ldr r0, [pc, #WINDOW]
    ldrb r0, [r0, #0xEE]
    rsb r0, r0, #156
    asr r6, r0, #1
    ldrsh r8, [r5, #0xC]
    bx lr
GAME:
    .word 0x02184CEC
WINDOW:
    .word WINDOW_AT

; the news line: window r4 stays open from line to line, and centring adds to its x each time, so start again at 31 & 7
news_align:
    mov r3, #7
    strb r3, [r4, #0xE8]
    mov r3, #1
    bx lr

; an entry of a list, 0x2C bytes: r0 = the entry, r2 = its text, r1 = 21, the room for it. A text that stays where it is
; (arm9 up to 020B8000, our own block) is not copied: the entry gets the byte 17 and, at +4, the address.
row_set:
    cmp r2, #0x20C0000
    blo row_point
    ldr ip, [pc, #BLOCK]
    cmp r2, ip
    blo row_copy
    ldr ip, [pc, #ARENA]
    ldr ip, [ip]
    cmp r2, ip
    blo row_point
row_copy:
    b #SNPRINTF
row_point:
    str r2, [r0, #4]
    mov ip, #0x17
    str ip, [r0]
    bx lr
; setText: r7 = r1 = the text, an entry's 17 followed to it
row_get:
    mov r7, r1
    cmp r1, #0
    bxeq lr
    ldrb ip, [r1]
    cmp ip, #0x17
    ldreq r1, [r1, #4]
    mov r7, r1
    bx lr
BLOCK:
    .word NEW
ARENA:
    .word ARENA_LO

; opens the field of a single character (r1 = x) three cells wide, around the same middle
field3:
    sub r1, r1, #13
    mov r3, #3
    b #OPEN

; the width of a sign in a number made of sprites: character ip, pen r1. All take 8 px, but "E" is the sprite YEN, which is
; 7 px wider than the one it replaces; so sums of money that end at an edge or stand in the middle still do.
sign_width:
    cmp ip, #0x45
    addeq r1, r1, #15
    addne r1, r1, #8
    bx lr

; setText for a number of one or two full-width digits in a field of 26 px: blanks of 9 or 6 px before it (codes 01-04)
number_field:
    push {r4, lr}
    sub sp, sp, #16
    mov r4, #0
    str r4, [sp]
    ldrb r4, [r1, #2]
    cmp r4, #0
    mov r4, #4
    movne r4, #3
    strb r4, [sp, #4]
    mov r4, #1
    movne r4, #2
    strb r4, [sp, #5]
    add ip, sp, #6
number_copy:
    ldrb r4, [r1], #1
    strb r4, [ip], #1
    cmp r4, #0
    bne number_copy
    add r1, sp, #4
    bl #SET_TEXT
    add sp, sp, #16
    pop {r4, pc}

; r0 = the first button of the save window r4: 6 OK if it is the only one (+C0), else 21 Yes
save_button:
    ldr r0, [r4, #0xC0]
    cmp r0, #1
    moveq r0, #6
    movne r0, #21
    bx lr

; the cursor of the name field: r2 = its x under letter r1 (from 0) of the text at sp+8, a string object that holds its bytes
; itself (+1) or, with bit 0 set, an address (+8). The game counts 13 px a letter; this takes their widths, text in the middle.
name_cursor:
    push {r4, r5, r6, r7, lr}
    mov r6, r1
    ldrb r0, [sp, #28]
    tst r0, #1
    ldrne r5, [sp, #36]
    addeq r5, sp, #29
    mov r0, #7
    bl name_width
    mov r2, #128
    cmp r0, #0
    beq name_cursor_end
    rsb r7, r0, #0x100
    mov r0, r6
    bl name_width
    mov r4, r0
    add r7, r7, r0
    add r0, r6, #1
    bl name_width
    cmp r0, r4
    addeq r0, r4, #12
    add r7, r7, r0
    asr r2, r7, #1
name_cursor_end:
    pop {r4, r5, r6, r7, pc}
; r0 = the width of the first r0 letters (2 bytes each, 7 at most) of the text r5
name_width:
    push {r4, lr}
    sub sp, sp, #24
    add r1, sp, #4
    mov r2, r5
    lsl r0, r0, #1
name_copy:
    mov ip, #0
    cmp r0, #0
    ldrbne ip, [r2], #1
    strb ip, [r1], #1
    sub r0, r0, #1
    cmp ip, #0
    bne name_copy
    ldrb r0, [sp, #4]
    cmp r0, #0
    beq name_width_end
    ldr r1, [pc, #GAME]
    ldr r1, [r1, #0x10]
    ldr r1, [r1, #0xC4]
    str r1, [sp]
    ldr r4, [pc, #WINDOW]
    mov r0, r4
    add r1, r4, #0xEE
    add r2, r4, #0xEF
    add r3, sp, #4
    bl #MEASURE
    ldrb r0, [r4, #0xEE]
name_width_end:
    add sp, sp, #24
    pop {r4, pc}

; the name the name screen starts with, into its list r0 of 16-bit characters (+4 how many, +8 room): 6, not 5
default_name:
    push {r4, r5, r6, lr}
    mov r4, r0
    ldr r5, [pc, #NAME_AT]
    mov r6, #6
name_next:
    ldr r1, [r4, #4]
    ldr r2, [r4, #8]
    cmp r1, r2
    blo name_room
    mov r0, r4
    mov r1, r5
    bl #PUSH
    b name_done
name_room:
    add r2, r1, #1
    str r2, [r4, #4]
    ldrh r2, [r5]
    ldr r0, [r4]
    add r0, r0, r1, lsl #1
    strh r2, [r0]
name_done:
    add r5, r5, #2
    subs r6, r6, #1
    bne name_next
    pop {r4, r5, r6, pc}
NAME_AT:
    .word DEFAULT_NAME
DEFAULT_NAME:
    .word 0x8285826A
    .word 0x82908285
    .word 0x82928285

; each turn of the opening movie's loop (r0 = the movie): the caption for this moment, as sprites 120-127 of the bottom
; screen. The table and the pictures are made by captions.py. The game itself stands still during a movie.
caption:
    push {r0, r4, r5, r6, r7, lr}
    ldr r0, [pc, #CLOCK]
    ldr r0, [r0]
    ldr r4, [pc, #TABLE]
caption_find:
    ldr r1, [r4]
    add r4, r4, #8
    cmp r1, r0
    bls caption_find
    ldr r5, [pc, #SHOWN_AT]
    ldr r1, [r5]
    cmp r1, r4
    beq caption_end
    str r4, [r5]
    ldr r6, [r4, #-4]
    ldr r1, [pc, #OAM]
    mov r2, #0x200
    mov r3, #8
caption_hide:
    str r2, [r1], #8
    subs r3, r3, #1
    bne caption_hide
    cmp r6, #0
    beq caption_end
    ldr r7, [r6], #4
    add r2, r6, r7, lsl #3
    add r0, r2, #8
    ldr r1, [pc, #TILES]
    svc #0x100000
    ldr r1, [pc, #PALETTE]
    ldr r2, [pc, #COLORS0]
    str r2, [r1]
    ldr r2, [pc, #COLORS2]
    str r2, [r1, #4]
    mov r1, #0x7000000   ; the board in the extras is made of sprites too: put the game's front ones a step behind
    add r1, r1, #0x400
    mov r3, #120
caption_back:
    ldrh r2, [r1, #4]
    tst r2, #0xC00
    orreq r2, r2, #0x400
    strh r2, [r1, #4]
    add r1, r1, #8
    subs r3, r3, #1
    bne caption_back
caption_show:
    ldr r2, [r6], #4
    str r2, [r1], #4
    ldr r2, [r6], #4
    strh r2, [r1], #4
    subs r7, r7, #1
    bne caption_show
caption_end:
    pop {r0, r4, r5, r6, r7, lr}
    b #MOVIE_STEP
CLOCK:
    .word 0x0218E258
TABLE:
    .word CAPTIONS
OAM:
    .word 0x070007C0
PALETTE:
    .word 0x050007E0
TILES:
    .word CAPTION_TILES
COLORS0:
    .word CAPTION_COLORS0
COLORS2:
    .word CAPTION_COLORS2
SHOWN_AT:
    .word SHOWN
SHOWN:
    .word 0
"""
# DEFAULT_NAME is Ｋｅｅｐｅｒ, two cp932 characters a word. Full-width, as the keyboard types: BACK takes off one at a time.

# (address, original word, what to do): a label to call, or the new word
HOOKS = [
    (0x02027BB8, 0xE2840070, "buffer_r0"),
    (0x020281B0, None, "copy_text"),      # bl strcpy
    (0x02028490, 0xE2843070, "buffer_r3"),
    (0x02028604, 0xE284B070, "buffer_fp"),
    (0x02028B14, 0xE1D200D6, "measure_step"),
    (0x02028E00, 0xE1D170D6, "draw_step"),
    (0x02028E48, 0xE2502001, "draw_x"),
    (0x02028BC4, None, "cells"),          # bl divide
    (0x02028CC4, 0xE3130C01, "centre"),
    (0x02028CC8, 0x0A000004, 0xEA000004),  # beq -> b, past the original's centring in whole cells
    (0x020285F8, 0x03A0A001, 0x03A0A002),  # typing: 2 characters every 3 frames
    # The shouts of the show's audience: bubble and place by the text's pixels, not its bytes.
    (0x0204D4F4, None, "shout_size"),     # bl strlen
    (0x0204D5AC, 0xE1D580FC, "shout_x"),
    # The news line: the game centres it with full-width blanks counted from its bytes. Now the window does it.
    (0x02064740, 0xCA00001C, 0xEA00001C),  # bgt -> b, past the blanks
    (0x0202CE6C, 0xE3A01018, 0xE3A0101F),  # x 24 -> 31: the middle of 15 cells is that of the panel
    (0x0202CEE0, 0xE3A03000, "news_align"),  # align 0 -> 1, centred
    # The rows of a list held 20 bytes of text, ten full-width letters.
    (0x0205E958, None, "row_set"),        # bl snprintf
    (0x02027B98, 0xE1A07001, "row_get"),
    # One-character fields: which screen shows the dramas, and the player's sex.
    (0x02053FA8, None, "field3"),
    (0x02059E34, None, "field3"),
    # The cursor on the drama screen's field: the size the audio field has (+78 = 2, not 1), around the same middle.
    (0x02053B70, 0xE595007C, 0xE3A01002),  # ldr r0, [r5, #0x7C] (r0 holds it already) -> mov r1, #2
    (0x02053B90, 0xE3A00030, 0xE3A00022),  # its x: 48 -> 34
    (0x02051000, 0xE2811008, "sign_width"),
    (0x02058EC0, None, "default_name"),   # bl 02058B0C, five pushes for しいくいん
    (0x02057E30, 0xE0222091, "name_cursor"),  # mla r2, r1, r0, r2: 13 px a letter
    # Month and day of the birthday: in the middle of their fields, not filled up with a full-width blank to two digits.
    (0x0205A3BC, 0xE3A02002, 0xE3A02001),  # digits, mov r2, #2 -> #1
    (0x0205A3E8, None, "number_field"),
    (0x0205A3F4, 0xE3A02002, 0xE3A02001),
    (0x0205A420, None, "number_field"),
    # A statement with one button is closed with OK, not Yes: "Your game will be saved.", "That furniture can't be removed."
    (0x0205E060, 0xE3A00015, "save_button"),  # mov r0, #21
    (0x02061E54, 0xE3A02015, 0xE3A02006),  # mov r2, #21 -> #6
    (0x02061E64, 0xE2422016, 0xE2422007),  # sub r2, r2, #22 -> #7: -1 as before, no second button
    (0x020445D0, None, "caption"),       # in the loop that plays the opening movie
    # The name keyboard opens on its letters, the cursor on A, not on the hiragana. Its constructor clears three words
    # in a loop; written out, that leaves room to set the page (+68) and the cursor's row (+96) to 1.
    (0x02057FF4, 0xE2840088, 0xE5842088),  # add r0, r4, #0x88 -> str r2, [r4, #0x88]
    (0x02057FFC, 0xE7801102, 0xE584208C),  # str r1, [r0, r2, lsl #2] -> str r2, [r4, #0x8C]
    (0x02058000, 0xE2822001, 0xE5842090),  # add r2, r2, #1 -> str r2, [r4, #0x90]
    (0x02058004, 0xE3520003, 0xE3A03001),  # cmp r2, #3 -> mov r3, #1
    (0x02058008, 0x3AFFFFFB, 0xE1A00000),  # blo -> nop
    (0x0205800C, 0xE5841068, 0xE5843068),  # str r1 -> r3, [r4, #0x68]
    (0x0205802C, 0xE5C41096, 0xE5C43096),  # strb r1 -> r3, [r4, #0x96]
]
STRCPY, DIVIDE, MEASURE, STRLEN, OPEN = 0x02010F60, 0x020160BC, 0x02028A74, 0x02010F44, 0x02029104
SNPRINTF, PUSH, MOVIE_STEP, SET_TEXT = 0x02010D7C, 0x020591E8, 0x020428D4, 0x02027B88
CALLS = {0x02058EC0: 0x02058B0C, 0x020281B0: STRCPY, 0x02028BC4: DIVIDE, 0x0204D4F4: STRLEN, 0x0205E958: SNPRINTF,
         0x02053FA8: OPEN, 0x02059E34: OPEN, 0x020445D0: MOVIE_STEP, 0x0205A3E8: SET_TEXT, 0x0205A420: SET_TEXT}  # the calls the hooks replace
CAPTION_TILES, (CAPTION_COLORS0, CAPTION_COLORS2) = captions.VRAM, captions.colors()
WINDOW_AT = NEW - 0x20    # a window object to measure with: only its +D8 to +EF are used, zeros in the block
LONGEST_NAME = ("あ" * 6).encode("cp932")     # the name screen takes 6 characters, 13 px at most each
LONGEST_NUMBER = ("０" * 3).encode("cp932")   # of a photo
TICKER_MAX = 63          # bytes of a news line: the game copies it into 64


def bl(at, to):
    return 0xEB000000 | (to - at - 8 >> 2) & 0xFFFFFF


@functools.lru_cache
def code():
    """(machine code at CODE, {label: address})."""
    ks = keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM)
    lines = [ln for ln in (ln.split(";")[0].strip() for ln in ASM.splitlines()) if ln]
    fixed = {n: globals()[n] for n in ("STRCPY", "DIVIDE", "MEASURE", "OPEN", "SNPRINTF", "PUSH", "WINDOW_AT", "NEW",
                                       "ARENA_LO", "MOVIE_STEP", "SET_TEXT", "CAPTION_TILES", "CAPTION_COLORS0", "CAPTION_COLORS2")}
    labels, at = {}, CODE
    for ln in lines:
        if ln.endswith(":"):
            labels[ln[:-1]] = at
        else:
            at += 4
    labels["CAPTIONS"] = at  # right after the code
    out = bytearray()
    for ln in lines:  # one at a time: keystone gets calls to fixed addresses wrong, so branches are done here
        if ln.endswith(":"):
            continue
        here, (op, _, arg) = CODE + len(out), ln.partition(" ")
        if op in ("b", "bl", "beq", "blo", "bls", "bne"):
            to = labels[arg] if arg in labels else fixed[arg[1:]]
            top = {"b": 0xEA, "bl": 0xEB, "beq": 0x0A, "blo": 0x3A, "bls": 0x9A, "bne": 0x1A}[op]
            out += struct.pack("<I", top << 24 | (to - here - 8 >> 2) & 0xFFFFFF)
        elif op == ".word":
            out += struct.pack("<I", (fixed | labels)[arg] if arg in fixed or arg in labels else int(arg, 16))
        else:
            if m := re.search(r"\[pc, #(\w+)\]", ln):  # a word after the code, by its label
                ln = ln.replace(m[1], str(labels[m[1]] - here - 8))
            enc = bytes(ks.asm(ln, here)[0])
            if len(enc) != 4:
                raise ValueError(f"{ln!r} is not one instruction")
            out += enc
    return bytes(out), labels


def patch(text):
    """The finished arm9 from an Arm9Text whose strings hold the English."""
    prog, labels = code()
    prog += captions.block(labels["CAPTIONS"])
    prog += bytes(-len(prog) % 4)
    pool_at = CODE + len(prog)
    arm9, pool = text.relocate(pool_at)
    if len(pool) > POOL_MAX:
        raise ValueError(f"{len(pool)} bytes of text have no place, the new block takes {POOL_MAX}")
    out = bytearray(arm9)

    def word(a, want, new):
        old = struct.unpack_from("<I", out, a - BASE)[0]
        if old != want:
            raise ValueError(f"{a:08X} holds {old:08X}, not the original {want:08X}")
        struct.pack_into("<I", out, a - BASE, new)
    for a, want, new in HOOKS:
        word(a, bl(a, CALLS[a]) if want is None else want, bl(a, labels[new]) if isinstance(new, str) else new)

    block = (bytes(CODE - NEW) + prog + pool)
    block += bytes(-len(block) % 32)
    first, last = struct.unpack_from("<II", out, PARAMS - BASE)
    listed = bytes(out[first - BASE:last - BASE])
    if last - BASE != len(out):
        raise ValueError("the autoload list is not the end of arm9")
    out[first - BASE:] = block + listed + struct.pack("<III", NEW, len(block), 0)
    word(PARAMS, first, first + len(block))
    word(PARAMS + 4, last, BASE + len(out))
    word(ARENA_LO, NEW, NEW + len(block))
    return bytes(out)


def ram(arm9):
    """read(address) -> the NUL-terminated bytes there once the game has started, on the original and on our build."""
    first, last, data = struct.unpack_from("<III", arm9, PARAMS - BASE)
    blocks = [(BASE, bytes(arm9[:data - BASE]))]
    for p in range(first - BASE, last - BASE, 12):
        at, size, _ = struct.unpack_from("<III", arm9, p)
        blocks.append((at, bytes(arm9[data - BASE:data - BASE + size])))
        data += size

    def read(a):
        for at, block in blocks:
            if at <= a < at + len(block):
                return block[a - at:block.index(b"\0", a - at)]
        raise ValueError(f"{a:08X} is outside the loaded code")
    return read


def patched(arm9):
    return struct.unpack_from("<I", arm9, ARENA_LO - BASE)[0] != NEW


# ---- font and encoding ----

@functools.lru_cache
def signs():
    """{character: (first row, rows)} of fonts/signs.txt."""
    out = {}
    text = "\n".join(ln for ln in SIGNS.read_text(encoding="utf-8").splitlines() if not ln.startswith(";"))
    for block in text.strip().split("\n\n"):
        head, *rows = block.split("\n")
        char, _, top = head.rpartition(" ")
        if len(char) != 1 or len({len(r) for r in rows}) != 1 or set("".join(rows)) - set("#."):
            raise ValueError(f"signs.txt: {head!r}")
        out[char] = int(top), rows
    return out


def font(part):
    """Adds the one-byte codes to kumafont.nftr (an nftr.Nftr)."""
    new = {}

    def add(c, glyph, width):
        part.widths[len(part.glyphs)] = width
        new[c] = len(part.glyphs)
        part.glyphs.append(glyph)

    def draw(top, rows):
        bits = 0
        for y in range(part.cell_h):
            for x in range(part.cell_w):
                r = y - top
                bits = bits << 1 | (0 <= r < len(rows) and x < len(rows[r]) and rows[r][x] == "#")
        return (bits << part.cell_size * 8 - part.cell_w * part.cell_h).to_bytes(part.cell_size, "big")

    count = len(part.glyphs)
    for px, c in PADS.items():
        add(c, draw(0, []), (0, 1, px - 1))
    add(0x20, draw(0, []), (0, 1, SPACE))
    for ch, c in [(chr(c), c) for c in range(0x21, 0x7F)] + list(CODES.items()):
        if ch in signs():
            top, rows = signs()[ch]
            add(c, draw(top, rows), (0, len(rows[0]), len(rows[0])))
            continue
        wide = COPIED.get(ch) or chr(ord(ch) + 0xFEE0)
        g = part.map[int.from_bytes(wide.encode("cp932"), "big")]
        part.widths[g] = (0, part.widths[g][1], part.widths[g][1])  # the font's step is 1 px off for q and M
        if ch in APART:
            wide = part.widths[g][1] + APART[ch]
            if wide > part.cell_w:
                raise ValueError(f"no room to move {ch}")
            moved = int.from_bytes(part.glyphs[g], "big") >> APART[ch]
            add(c, moved.to_bytes(part.cell_size, "big"), (0, wide, wide))
            continue
        add(c, part.glyphs[g], part.widths[g])
    first, last = min(new), max(new)
    part.width_runs.append((count, len(part.glyphs) - 1))
    part.maps.insert(0, (first, last, 1, new))
    part.map.update(new)


@functools.lru_cache
def advances():
    """{one-byte code: px it moves the pen}, from the original ROM's font plus ours."""
    import ndspy.rom

    import build
    import nftr
    part = nftr.Nftr(ndspy.rom.NintendoDSRom(build.ROM.read_bytes()).getFileByName("data/kumafont.nftr"))
    font(part)
    out = {c: part.widths[g][2] + 1 for c, g in part.map.items() if c < 0x100}
    for c in range(0x824F, 0x829B):  # the game's own digits and letters
        if c in part.map:
            out[c] = part.widths[part.map[c]][2] + 1
    return out


def width(raw):
    """Pixels the widest line of encoded text takes in the window (as the game measures it, the last gap included), with
    the longest player's name for %1 and a photo's number for %s."""
    raw = raw.replace(b"%1", LONGEST_NAME).replace(b"%s", LONGEST_NUMBER)
    best = 0
    for line in raw.split(b"\n"):
        x = i = 0
        while i < len(line):
            wide = line[i] >= 0x80
            c = int.from_bytes(line[i:i + 1 + wide], "big")
            x += advances().get(c, CELL)
            i += 1 + wide
        best = max(best, x)
    return best


def pad(px):
    """Blanks that move the pen px pixels."""
    out = b""
    for step, c in PADS.items():
        out += bytes([c]) * (px // step)
        px %= step
    return out


def decode(raw):
    """Text of encoded bytes, without the blanks of pad()."""
    text = raw.decode("cp932")
    for c in PADS.values():
        text = text.replace(chr(c), "")
    for ch, c in CODES.items():
        text = text.replace(chr(c), ch)
    return text


def encode(text, centre=0):
    """English with [n] as line break -> bytes. centre: the box's width in px, to centre each line in it."""
    text = text.replace("[n]", "\n")
    if "[" in text:
        raise ValueError(f"unknown code in {text!r}")
    for a, b in KERN:
        text = text.replace(a + b, a + chr(PADS[1]) + b)
    raw = b"".join(bytes([CODES[ch]]) if ch in CODES else ch.encode("cp932") for ch in text)
    if centre:
        raw = b"\n".join(pad((centre - width(ln) + 1) // 2) + ln if ln.strip() else ln for ln in raw.split(b"\n"))
    return raw
