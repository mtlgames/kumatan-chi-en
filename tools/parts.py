"""parts.py: which codec reads and writes each part of the ROM. Every codec: X(data), edit, .save().

Files without a codec go into the build as they are: `.mbs` and `.nanr` (cut up and animate the pictures, no text),
`.sdat` (sound) and `.mods` (the opening movie: its captions are phase 6, docs/re/graphics.md)."""
import kds
import nftr
import nitro

CODECS = {"kds": kds.Kds, "nftr": nftr.Nftr, "ncgr": nitro.Ncgr, "nclr": nitro.Nclr, "nscr": nitro.Nscr,
          "ncer": nitro.Ncer, "ftx": nitro.Ftx}
AS_IS = {"mbs", "nanr", "sdat", "mods"}


def files(rom):
    """(file id, path, bytes) for every named file."""
    def walk(folder, base):
        for i, name in enumerate(folder.files):
            yield folder.firstID + i, base + name
        for name, sub in folder.folders:
            yield from walk(sub, base + name + "/")
    for fid, path in walk(rom.filenames, ""):
        yield fid, path, bytes(rom.files[fid])


def codec(path):
    """The codec class for a file name, None for a file kept as it is; an unknown type is an error."""
    ext = path.rsplit(".", 1)[-1].lower()
    if ext not in CODECS and ext not in AS_IS:
        raise ValueError(f"no rule for {path}")
    return CODECS.get(ext)
