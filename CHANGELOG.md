# Changelog

codec has no version yet. From 0.1.0 on it follows semantic versioning with
the 0.x rule: a minor version (0.1 -> 0.2) may break code, a patch version
never does.

## Unreleased

- **WebPs are written without loss**: `image.webp.encode(a, pic&)`. Every pixel
  comes back as it was. Photos come out as small as libwebp's default makes
  them, pages and icons up to a third smaller, in half its time; `.level` and
  `.exif` are as a PNG's.
- **A name from another library gets codec's own**: `imread`, `stbi_loadf`,
  `get_pixel` or `sample_rate` is an error that says what the thing is called
  here. The list is `guesses.nox`.
- **Every reader takes `Limits`.** `image.decode(a, bytes, .{ .max_pixels = 4_000_000 })`
  and `sound.decode(a, bytes, .{ .max_samples = ... })` refuse a file that asks
  for more with `.too_large`, before memory is taken. An animation's frames
  count together. Without them a file gets at most 2^28 pixels or samples, a
  gigabyte (for sounds it was four).
- **PNGs can be read by rows**: `image.png.open`, as `image.jpeg.open`.
  `image.png.decode` is 1.6 to 2 times as fast as it was, in less than half
  the memory.
- **PNGs can be written by rows**: `image.png.begin` writes to an `io.Writer`.
  They are written about four times as fast as before with the compressor that
  Nox's library has now, and `.best` makes files up to a sixth smaller.
- **Animations one frame at a time**: `image.frames(a, bytes)`, in the memory of
  one picture, with the part that each frame changes. GIFs are read three times
  as fast as before, lossy WebPs in 60 % of the time.
- **JPEGs are read in two thirds of the time**, which is about what
  libjpeg-turbo takes: a 12-megapixel photo in 60 ms, a progressive one in 130.
- **Pictures in the pixels you ask for**: `image.decode_as(u16, a, bytes)` keeps
  all of a 16-bit PNG, `Rgba16` and `u8` are there too, and `RgbaFloat` is linear
  light. `png.encode` writes 16 bits for the pixels that have them, `image.convert`
  makes one kind of another, and `image.info` says a file's `.bits`. A JPEG's
  brightness alone (`u8`) takes half the time of its colours.
- **Colour profiles are read**: a photo in Display P3 (iPhones) or Adobe RGB comes
  out as sRGB with the colours it should have, from JPEG, PNG and WebP, and so do
  PNGs with `gAMA` and `cHRM` or `cICP` (HDR with PQ). `RgbaFloat` keeps what sRGB
  has no room for. `decode_as([4]u8, a, bytes)` gives a file's own numbers, for
  pictures that aren't colours, as grey does.
- **What cameras write beside a photo**: `image.exif(bytes)` gives when, with what,
  how and where it was taken, from JPEG, PNG and WebP, and `encode`'s `.exif` option
  writes it into a JPEG or a PNG. Without it a written picture says nothing.
- A PNG with an EXIF orientation is turned upright, as browsers and `jpeg` do,
  and `image.info` reads a PNG up to its pixels for it.
- **`image.thumbnail(a, bytes, side)`** makes a small picture of any file,
  and reads a JPEG at a fraction of its size for it. `image.jpeg.decode_at`
  gives a whole JPEG at a half, a quarter or an eighth.
- **Breaks code:** `encode_with` is gone; `encode` takes the options:
  `image.jpeg.encode(a, pic&, .{ .quality = 75 })`.
- **Breaks code:** `image.deflate` is gone: `std.compress.zlib.compress(a, bytes)`
  and `std.compress.flate.compress(a, bytes)` do the same.
- **Breaks code:** `image.FloatImage`, `hdr.decode_float` and `hdr.encode_float`
  are gone. A picture of light is an `ImageOf(RgbaFloat)`, with opacity:
  `image.decode_as(image.RgbaFloat, a, bytes)` and `image.hdr.encode(a, pic&)`.
- 16 bits become 8 by rounding, not by leaving out the lower ones, and
  `png.begin`'s grey kinds write a colour's brightness, not its red.
- `image.info` gives the size of any picture, also of one too large to decode.
- Fixed: a PNG whose data don't fit its size, a GIF or WebP with many small
  frames, and a Vorbis file with huge codebooks could take many gigabytes. An
  HDR file with an endless run made the program panic. When memory ran out, a
  WebP said that it was damaged, and a GIF went on with a wrong frame.

## 30 December 2026

- Pictures and sounds moved here from [media](https://github.com/Neperion/media),
  which has them as `media.image` and `media.sound`.
- JPEGs by rows and at smaller sizes: `image.jpeg.open`. Reading one is
  about 2.6 times as fast as it was in media.
- Sounds a piece at a time, with exact jumps: `sound.open`.
