# Writes the photos tests/exif_test.nox reads, with EXIF data as Pillow
# writes them (which are its own code, apart from ours), and by hand what
# files in the wild have wrong. `--check` has Pillow and exifread read what
# the test wrote.
import io, os, struct, sys, zlib
from PIL import Image, ExifTags
from PIL.TiffImagePlugin import IFDRational as R
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")
os.makedirs(here, exist_ok=True)
if sys.argv[1:] == ["--check"]:
    import exifread
    bad = 0
    def same(what, got, want):
        global bad
        ok = got == want if not isinstance(want, float) else abs(float(got) - want) <= 1e-9 * abs(want)
        if not ok:
            print(what, "is", got, "not", want)
            bad += 1
    for name in ["out_exif.jpg", "out_exif.png", "out_exif.webp"]:
        path = os.path.join(here, name)
        exif = Image.open(path).getexif()
        camera, place = exif.get_ifd(ExifTags.IFD.Exif), exif.get_ifd(ExifTags.IFD.GPSInfo)
        same("make", exif[0x010f], "Nox")
        same("artist", exif[0x013b], "A. Person")
        assert 0x0112 not in exif
        same("exposure", (camera[0x829a].numerator, camera[0x829a].denominator), (1, 250))
        same("f", float(camera[0x829d]), 1.8)
        same("iso", camera[0x8827], 640)
        same("taken", camera[0x9003], "2026:12:31 17:05:09")
        same("fraction", camera[0x9291], "007000000")
        same("offset", camera[0x9011], "-03:30")
        same("compensation", float(camera[0x9204]), -2 / 3)
        same("latitude", (place[1], place[3]), ("S", "W"))
        d, m, s = map(float, place[2])
        assert abs(d + m / 60 + s / 3600 - 33.856784) < 1e-8
        same("altitude", (place[5], float(place[6])), (b"\x01", 12.5))
        if not name.endswith(".webp"):      # (where exifread wants a JPEG's "Exif" before the data)
            with open(path, "rb") as f: tags = exifread.process_file(f, details=False)
            same("exifread's lens", str(tags["EXIF LensModel"]), "50 mm")
            same("exifread's date", str(tags["EXIF DateTimeOriginal"]), "2026:12:31 17:05:09")
            assert not [t for t in tags if "Thumbnail" in t], tags
        print(name + ":", "DIFFERS" if bad else "ok")
    sys.exit(bad)

photo = Image.new("RGB", (24, 16))
photo.putdata([(x * 10, y * 15, 90) for y in range(16) for x in range(24)])
def data(place=True, orientation=1):
    e = Image.Exif()
    e[0x010f] = "Example "
    e[0x0110] = "Camera 7"
    e[0x0112] = orientation
    e[0x0131] = "1.0"
    e[0x8298] = "\u00a9 M\u00fcller".encode()
    e._ifds[ExifTags.IFD.Exif] = {
        0x829a: R(1, 250), 0x829d: R(18, 10), 0x8827: 640, 0x9000: b"0232", 0x9003: "2026:12:31 17:05:09", 0x9011: "+01:00",
        0x9204: R(-2, 3), 0x9209: 0x19, 0x920a: R(675, 100), 0x9291: "25", 0xa405: 24, 0xa434: "back camera f/1.8"}
    if place:
        e._ifds[ExifTags.IFD.GPSInfo] = {0: b"\2\3\0\0", 1: "N", 2: (52.0, 31.0, 12.45), 3: "W", 4: (13.0, 24.0, 17.88), 5: b"\1", 6: R(125, 10), 16: "T", 17: R(2700, 10)}
    return e
photo.save(os.path.join(here, "exif.jpg"), quality=90, exif=data())
photo.save(os.path.join(here, "exif_turned.png"), exif=data(place=False, orientation=6))
photo.save(os.path.join(here, "exif.webp"), quality=90, exif=data())
photo.save(os.path.join(here, "exif_none.jpg"), quality=90)
back = Image.open(os.path.join(here, "exif.jpg")).getexif()
assert back.get_ifd(ExifTags.IFD.GPSInfo)[17] == 270

# TIFF by hand, in the other byte order, with values that say nothing
def table(at, fields):
    body, more = struct.pack("<H", len(fields)), b""
    at += 2 + 12 * len(fields) + 4
    for tag, kind, count, b in fields:
        if len(b) > 4:
            body += struct.pack("<HHII", tag, kind, count, at + len(more))
            more += b + bytes(len(b) & 1)
        else: body += struct.pack("<HHI", tag, kind, count) + b.ljust(4, b"\0")
    return body + bytes(4) + more
def tiff(first, camera, place):
    n = 8 + len(table(0, first + [(0x8769, 4, 1, bytes(4)), (0x8825, 4, 1, bytes(4))]))
    c = table(n, camera)
    p = table(n + len(c), place)
    return b"II*\0\x08\0\0\0" + table(8, first + [(0x8769, 4, 1, struct.pack("<I", n)), (0x8825, 4, 1, struct.pack("<I", n + len(c)))]) + c + p
two = lambda *v: struct.pack(f"<{len(v)}I", *v)
odd = tiff(
    [(0x010f, 2, 6, b"\xff\xfeabc\0"), (0x0110, 2, 8, b"   X   \0"), (0x0131, 2, 9, b"        \0"), (0x013b, 2, 1 << 30, two(8)), (0x0112, 3, 1, b"\x09\0")],
    [(0x829a, 5, 1, two(1, 0)), (0x829d, 5, 1, two(0, 1)), (0x8827, 3, 1, b"\0\0"), (0x9003, 2, 20, b"0000:00:00 00:00:00\0"), (0x920a, 5, 1, two(50, 1)), (0x9204, 10, 1, two(0, 0))],
    [(1, 2, 2, b"N\0"), (2, 5, 3, two(0, 0, 0, 0, 0, 0)), (3, 2, 2, b"E\0"), (4, 5, 3, two(0, 0, 0, 0, 0, 0))])
void = tiff([], [(0x9003, 2, 20, b"2026-02-30 10:00:00\0")], [(1, 2, 2, b"N\0"), (2, 5, 3, two(1, 1, 0, 1, 0, 1)), (3, 2, 2, b"E\0"), (4, 5, 3, two(1, 1, 0, 1, 0, 1)), (9, 2, 2, b"V\0")])
short = tiff([], [(0x9003, 2, 20, b"2024:02:29 23:59:60\0"), (0x9011, 2, 7, b"   :  \0")], [(1, 2, 2, b"S\0"), (2, 5, 1, two(335, 10)), (3, 2, 2, b"E\0"), (4, 5, 2, two(151, 1, 30, 1))])
plain = io.BytesIO()
photo.save(plain, "JPEG", quality=90)
plain = plain.getvalue()
for name, b in [("odd", odd), ("void", void), ("short", short)]:
    part = b"\xff\xe1" + struct.pack(">H", len(b) + 8) + b"Exif\0\0" + b
    open(os.path.join(here, f"exif_{name}.jpg"), "wb").write(plain[:2] + part + plain[2:])
print("written to", here)
