# Writes the pictures tests/colours_test.nox reads, whose colours are other
# than sRGB, and beside each what they are as sRGB:
#
#   .rgba     8 bits, by littleCMS (in Pillow) from the profile in the file
#   .light    linear light as f32, RGBA, by the published matrices and curves
#
# The profiles are made here, as phones, cameras and programs have them.
import io, os, struct, sys, zlib
from PIL import Image, ImageCms
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")
os.makedirs(here, exist_ok=True)

# ---- profiles
fixed = lambda v: struct.pack(">i", round(v * 65536))
xyz = lambda *v: b"XYZ \0\0\0\0" + b"".join(map(fixed, v))
gamma = lambda g: b"curv\0\0\0\0" + struct.pack(">IH", 1, round(g * 256))
table = lambda f, n: b"curv\0\0\0\0" + struct.pack(f">I{n}H", n, *[round(f(i / (n - 1)) * 65535) for i in range(n)])
para = lambda kind, *v: b"para\0\0\0\0" + struct.pack(">HH", kind, 0) + b"".join(map(fixed, v))
def text(s, old):
    if old: return b"desc\0\0\0\0" + struct.pack(">I", len(s) + 1) + s.encode() + b"\0" + bytes(78)
    return b"mluc\0\0\0\0" + struct.pack(">II2s2sII", 1, 12, b"en", b"US", 2 * len(s), 28) + s.encode("utf-16-be")
def profile(space, tags, old=False):
    tags = [(b"desc", text("a test", old)), (b"wtpt", xyz(0.9642, 1, 0.8249))] + tags
    body, table, at = b"", b"", 132 + 12 * len(tags)
    for name, data in tags:
        table += name + struct.pack(">II", at + len(body), len(data))
        body += data + bytes(-len(data) % 4)
    head = struct.pack(">I4sI4s4s4s12s4s4s", at + len(body), b"\0\0\0\0", 0x02100000 if old else 0x04300000, b"mntr", space, b"XYZ ", bytes(12), b"acsp", bytes(4))
    return (head + bytes(68 - len(head)) + xyz(0.9642, 1, 0.8249)[8:]).ljust(128, b"\0") + struct.pack(">I", len(tags)) + table + body
def rgb(primaries, curve, old=False):
    r, g, b = primaries
    return profile(b"RGB ", [(b"rXYZ", xyz(*r)), (b"gXYZ", xyz(*g)), (b"bXYZ", xyz(*b)), (b"rTRC", curve), (b"gTRC", curve), (b"bTRC", curve)], old)
# (as they are in Apple's Display P3, Adobe's RGB (1998) and Kodak's ProPhoto)
SRGB = [(0.43607, 0.22249, 0.01392), (0.38515, 0.71687, 0.09708), (0.14307, 0.06061, 0.71410)]
P3 = [(0.51512, 0.24120, -0.00105), (0.29198, 0.69225, 0.04189), (0.15710, 0.06657, 0.78407)]
ADOBE = [(0.60974, 0.31111, 0.01947), (0.20528, 0.62567, 0.06087), (0.14919, 0.06322, 0.74457)]
PROPHOTO = [(0.79767, 0.28804, 0.0), (0.13519, 0.71188, 0.0), (0.03134, 0.00009, 0.82491)]
APPLE = para(3, 2.4, 1 / 1.055, 0.055 / 1.055, 1 / 12.92, 0.04045)
unbent = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
profiles = {
    "p3": rgb(P3, APPLE),
    "adobe": rgb(ADOBE, gamma(563 / 256), True),
    "prophoto": rgb(PROPHOTO, para(3, 1.8, 1, 0, 1 / 16, 1 / 32)),
    "table": rgb(P3, table(unbent, 1024), True),
    "srgb": rgb(SRGB, table(unbent, 1024), True),
    "grey": profile(b"GRAY", [(b"kTRC", gamma(1.8))]),
}

# (some by themselves, for tests/decoders_fuzz.nox)
for name in ["p3", "adobe", "table", "grey"]:
    open(os.path.join(here, f"colours_{name}.icc"), "wb").write(profiles[name])

# ---- pictures: 512 colours of the whole cube, then dark ones, then greys
w, h = 32, 24
steps = [0, 36, 73, 109, 146, 182, 219, 255]
colours = [(r, g, b) for r in steps for g in steps for b in steps]
colours += [(i % 16 * 2, i // 16 * 4, (i * 7) % 32) for i in range(128)] + [(2 * i, 2 * i, 2 * i) for i in range(128)]
photo = Image.new("RGB", (w, h))
photo.putdata(colours)
opacity = Image.new("L", (w, h))
opacity.putdata([(i * 5) % 256 for i in range(w * h)])

def managed(pic, icc):
    to = ImageCms.createProfile("sRGB")
    # (0x0100: without its shortcuts, which are less exact)
    turn = ImageCms.buildTransform(ImageCms.ImageCmsProfile(io.BytesIO(icc)), to, pic.mode, "RGB", ImageCms.Intent.RELATIVE_COLORIMETRIC, 0x0100)
    return ImageCms.applyTransform(pic, turn)
def expect(path, icc):
    pic = Image.open(path)
    assert pic.info["icc_profile"] == icc, path
    alpha = pic.convert("RGBA").getchannel("A")
    plain = pic.convert("L") if icc[16:20] == b"GRAY" else pic.convert("RGB")
    out = managed(plain, icc)
    out.putalpha(alpha)
    open(path + ".rgba", "wb").write(out.tobytes())
def save(name, pic, icc, **kw):
    path = os.path.join(here, name)
    pic.save(path, icc_profile=icc, **kw)
    expect(path, icc)
    return path

path = save("colours_p3.jpg", photo.resize((w * 4, h * 4), Image.NEAREST), profiles["p3"], quality=95, subsampling=0)
# its profile in three parts, as long ones are
data = open(path, "rb").read()
at = data.index(b"\xff\xe2")
long = struct.unpack(">H", data[at + 2:at + 4])[0]
icc = data[at + 18:at + 2 + long]
assert icc == profiles["p3"]
cut = [icc[:200], icc[200:333], icc[333:]]
parts = b"".join(b"\xff\xe2" + struct.pack(">H", 16 + len(c)) + b"ICC_PROFILE\0" + bytes([i + 1, 3]) + c for i, c in enumerate(cut))
open(path, "wb").write(data[:at] + parts + data[at + 2 + long:])
expect(path, icc)
save("colours_grey.jpg", photo.convert("L"), profiles["grey"], quality=95)
half = photo.copy()
half.putalpha(opacity)
save("colours_adobe.png", half, profiles["adobe"])
save("colours_prophoto.png", photo, profiles["prophoto"])
save("colours_table.png", photo, profiles["table"])
save("colours_srgb.png", photo, profiles["srgb"])
save("colours_palette.png", photo.quantize(64), profiles["p3"])
grey = photo.convert("L")
grey.putalpha(opacity)
save("colours_grey.png", grey, profiles["grey"])
save("colours_p3.webp", half, profiles["p3"], lossless=True, exact=True)

# ---- PNGs that say it without a profile, and of 16 bits
def png(name, chunks, depth=8, interlaced=False, scale=1):
    pixels = [[v * 257 if depth == 16 else v for v in p] for p in colours]
    flat = lambda some: b"".join(struct.pack(">3H" if depth == 16 else ">3B", *p) for p in some)
    passes = [(0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)] if interlaced else [(0, 0, 1, 1)]
    rows = b"".join(b"\0" + flat(pixels[y * w + x] for x in range(x0, w, dx)) for x0, y0, dx, dy in passes for y in range(y0, h, dy))
    chunk = lambda kind, body: struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    file = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, depth, 2, 0, 0, interlaced))
    for kind, body in chunks: file += chunk(kind, body)
    open(os.path.join(here, name), "wb").write(file + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))
def light(name, curve, matrix):
    out = b""
    for p in colours:
        v = [curve(c / 255) for c in p]
        out += struct.pack("<4f", *[sum(m * x for m, x in zip(row, v)) for row in matrix], 1)
    open(os.path.join(here, name + ".light"), "wb").write(out)
def pq(v):
    p = v ** (32 / 2523)
    return (max(p - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * p)) ** (16384 / 2610) * 10000 / 203
# light of BT.2020 (as in BT.2087, with more digits) and of Display P3 as sRGB's
FROM_2020 = [(1.660491, -0.587641, -0.072850), (-0.124550, 1.132900, -0.008349), (-0.018151, -0.100579, 1.118730)]
FROM_P3 = [(1.224940, -0.224940, 0), (-0.042057, 1.042057, 0), (-0.019638, -0.078636, 1.098274)]
SAME = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
places = lambda *v: struct.pack(">8I", *[round(c * 100000) for c in v])
iccp = lambda icc: b"a test\0\0" + zlib.compress(icc)
IN_2020 = places(0.3127, 0.3290, 0.708, 0.292, 0.170, 0.797, 0.131, 0.046)
png("colours_linear.png", [(b"gAMA", struct.pack(">I", 100000)), (b"cHRM", IN_2020)])
light("colours_linear.png", lambda v: v, FROM_2020)
png("colours_pq.png", [(b"cICP", bytes([9, 16, 0, 1])), (b"iCCP", iccp(profiles["adobe"]))], 16)
light("colours_pq.png", pq, FROM_2020)
png("colours_p3_deep.png", [(b"iCCP", iccp(profiles["p3"])), (b"gAMA", struct.pack(">I", 45455))], 16, True)
light("colours_p3_deep.png", unbent, FROM_P3)
png("colours_p3_short.png", [(b"cICP", bytes([12, 13, 0, 1]))])
light("colours_p3_short.png", unbent, FROM_P3)
# (what most programs write for sRGB, which is what it stands for)
png("colours_usual.png", [(b"gAMA", struct.pack(">I", 45455)), (b"cHRM", places(0.3127, 0.3290, 0.64, 0.33, 0.30, 0.60, 0.15, 0.06))])
light("colours_usual.png", unbent, SAME)
# profiles that say nothing: cut short, not one, a printer's, and one that
# is endless when it is taken apart (these are as `colours_usual.png` is)
png("colours_bad_cut.png", [(b"iCCP", iccp(profiles["p3"][:300]))])
png("colours_bad_text.png", [(b"iCCP", iccp(b"not a profile" * 30))])
png("colours_bad_cmyk.png", [(b"iCCP", iccp(profile(b"CMYK", [(b"A2B0", b"mft2" + bytes(60))])))])
png("colours_bad_bomb.png", [(b"iCCP", b"a test\0\0" + zlib.compress(bytes(64 << 20), 9))])
print("written to", here)
