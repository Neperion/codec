# codec

Pictures and sound files read and written, in [Nox](https://github.com/Neperion/nox)
alone: no C library behind it, the same code on Linux, Windows, macOS and
in a page. A program holds only the formats it names.

```nox
codec := import("codec");
pic := try codec.image.decode(a, bytes);        // PNG, JPEG, GIF, WebP, QOI, BMP, TGA, ICO/CUR or HDR, from its first bytes
defer pic mut&.drop(a);
file := try codec.image.jpeg.encode(a, pic&);
clip := try codec.sound.decode(a, song);        // WAV, FLAC, Ogg Vorbis, Opus, MP3 or MP2
defer clip mut&.drop(a);
```

| | Read | Written |
|---|---|---|
| PNG | every colour type and depth, all 16 bits of the deep ones, palettes, tRNS, interlaced | compressed, in the smallest colour layout, 8 or 16 bits |
| JPEG | baseline and progressive, grey, YCbCr, RGB, CMYK, turned by its EXIF | baseline, any quality |
| GIF | with its animation | |
| WebP | lossy, lossless, opacity, animations | without loss |
| Radiance HDR | as light or cut off at white | yes |
| QOI, BMP, TGA, ICO/CUR | yes | yes |
| WAV | PCM 8/16/24/32, float | 16-bit or float |
| FLAC | every bit depth up to 32 | |
| Ogg Vorbis | any channels, as libvorbis decodes it | |
| Ogg Opus | SILK, CELT and hybrid, up to 255 channels, as libopus decodes it | |
| MP3, MP2 | MPEG-1, 2 and 2.5, Layers I to III, as minimp3 decodes them, gapless | |

The windows, input, fonts and the mixer that plays sounds are in
[media](https://github.com/Neperion/media), which has these as
`media.image` and `media.sound`.

## Getting started

You need [Nox](https://github.com/Neperion/nox) (its README says how to
install it or build it from source). Add codec to your project's
`build.nox`, with the commit you want:

```sh
nox fetch --save codec https://github.com/Neperion/codec/archive/COMMIT.tar.gz
```

Then `import("codec")`, or one part of it alone: `import("codec/image.nox")`,
`import("codec/sound.nox")`.

## Pictures

```nox
image := import("codec/image.nox");
bytes := try std.fs.read_file(s, a, "sprites.png"&);
pic := try image.decode(a, bytes);
defer pic mut&.drop(a);
// pic.width, pic.height, pic.pixels: *mut []image.Rgba (r, g, b, a: what GPUs call RGBA8)
file := try image.qoi.encode(a, pic&);      // also image.png/bmp/tga.encode, image.ico.encode(a, sizes)
icon := try image.ico.decode_icon(a, bytes, 32);  // the picture nearest 32 pixels, .hot_x/.hot_y for a pointer
small := try image.png.encode(a, pic&, .{ .level = .best });      // .fast, .default, .best
page := try image.webp.encode(a, pic&);     // every pixel as it is, about a quarter smaller than a PNG
photo := try image.jpeg.encode(a, pic&, .{ .quality = 75, .chroma = .full });   // else 90 and .half
thumb := try image.thumbnail(a, bytes, 256);      // at most 256 pixels wide and high, in its own shape
fixed := try image.resize(a, pic&, 160, 90);      // a new picture of exactly that size
about := try image.info(bytes);             // .width, .height, .format, .bits, .orientation: from the first bytes, nothing decoded
```

`decode` gives 8 bits of red, green, blue and opacity a pixel. `decode_as` gives
the pixels you name, and everything that they have room for:

```nox
heights := try image.decode_as(u16, a, bytes);              // grey, 16 bits: height maps, scans, X-rays
sky := try image.decode_as(image.RgbaFloat, a, bytes);      // linear light, with what is brighter than white
heights&.at(x, y)                                           // a u16
file := try image.png.encode(a, heights&);                  // a 16-bit grey PNG
shown := try image.convert(image.Rgba, a, heights&);        // the same picture in other pixels
```

| Pixels | |
|---|---|
| `Rgba` | 8 bits of red, green, blue and opacity (GPUs' RGBA8): `image.Image` |
| `Rgba16` | 16 bits of each (RGBA16) |
| `RgbaFloat` | linear light, 1 is white, opacity from 0 to 1 (RGBA32F) |
| `u8`, `u16` | grey: a colour's brightness as JPEG has it |
| `[4]u8`, `[4]u16` | four numbers that aren't a colour: normal maps, masks |

Colours are sRGB's, whatever the file's are: a photo from an iPhone (Display P3)
or a camera (Adobe RGB) looks as it should, not paler. JPEG, PNG and WebP say
theirs in an ICC profile, PNG also in chunks of its own, HDR ones (PQ) too. What
sRGB has no room for, brighter light and stronger colours, is kept in
`RgbaFloat`, above 1 and below 0. Grey and plain numbers stay the file's own.

What a camera wrote beside a photo is there too:

```nox
about := image.exif(bytes)? orelse return;      // null: the file says nothing
about.model                                     // "iPhone 15 Pro"
about.taken                                     // 2026-12-31, 17:05:09, and the clock's offset from UTC if the file has it
about.exposure                                  // 0.004 seconds; .f_number, .iso, .focal_length, .lens, .flash...
about.place                                     // .latitude and .longitude in degrees, .altitude, .direction

about.place = null;                             // before it is published
file := try image.jpeg.encode(a, pic&, .{ .exif = about });     // or png, webp
```

A written picture says nothing of the photo unless it is given: no place by
accident, and no old preview that shows what was cut away.

`info(bytes).bits` says whether a file has more than 8 bits. Pixels of whole
numbers are sRGB as the file has them, so changing them to or from light undoes
the curve or does it again, and 16 bits come back as they were. `resize`,
`png.encode`, `jpeg.encode`, `webp.encode` (which keeps 8 bits), `hdr.encode` and
the readers by rows below take any of them; the other writers take `Rgba`.

An animation (GIF or WebP) comes a frame at a time, in the memory of one
picture; a picture that doesn't move is an animation of one frame:

```nox
anim := try image.frames(a, bytes);         // .width, .height, .loops (0: forever)
defer anim mut&.drop();
while (try anim mut&.next())? => frame: {
    show(frame.image, frame.delay);         // the whole picture, for `delay` seconds
}
anim mut&.rewind();                         // the first frame comes next again
```

`frame.changed` is the part of the picture that may differ from the frame
before: all that has to go to the GPU again. `image.gif.decode_frames` and
`image.webp.decode_frames` give every frame at once, each a picture of its own.

A PNG or a JPEG can also be read a few rows at a time, so that a large picture
never has to be whole in memory. A JPEG can be made smaller while it is read:

```nox
d := try image.png.open(a, bytes);                  // d.width, d.height
d := try image.jpeg.open(a, bytes, .quarter);       // or .whole, .half, .eighth: d&.out_width(), d&.out_height()
defer d mut&.drop();
rows := try a.alloc(image.Rgba, usize.from(d&.out_width()) * 16);
defer a.free(rows);
while true {
    n := try d mut&.rows(rows);                     // up to 16 rows, 0 after the last
    if n == 0 { break }
    ...
}
```

The rows come in the kind of pixels that `rows` has: `a.alloc(u16, ...)` for
16-bit grey.

All the memory is taken by `open`: a few rows, but for an interlaced PNG or a
progressive JPEG, whose rows aren't one after the other in the file. The rows
come as the file has them: `d.orientation` is how its EXIF says to turn them
(`image.decode` and `image.thumbnail` do).

A PNG is written the same way, so a picture of any size goes from one file to
another in a few rows' memory:

```nox
e := try image.png.begin(a, out mut&, d.width, d.height, .rgb);     // `out` is an io.Writer; or .rgba, .grey, .grey_alpha, .rgb16...
defer e mut&.drop();
while true {
    n := try d mut&.rows(rows);
    if n == 0 { break }
    try e mut&.rows(rows[..n * usize.from(d.width)]);
}
try e mut&.finish();
```

Pictures can be read and written on any number of threads at once, each
call with an allocator its thread may use.

- `image.thumbnail` reads a JPEG at the smallest of its sizes that is large
  enough, so a 12-megapixel photo takes 29 ms (-O fast) where `decode` and
  `resize` take 122. A picture that is small enough already stays as it is.
- `image.resize` makes a picture of the size given, stretched if the
  shapes differ. Both sizes cover the same area: smaller, a pixel is the
  average of the area it covers, with parts of pixels at its edges;
  larger, it is between the nearest pixels' middles (bilinear). Each
  direction goes by its own rule. Averages are of the sRGB values, weighted
  by opacity, and exact until they are rounded once, so one colour stays
  that colour; of `RgbaFloat`s they are of the light itself. A
  12-megapixel photo to half its size: about 0.07 s (-O fast).
- `image.info` gives the size `decode` would, and the EXIF orientation it
  turns a JPEG or a PNG by (5 to 8: the sides change places; `width` and `height`
  are those of the upright picture). The first 128 KB of a file are nearly
  always enough; `.truncated` asks for more. To plan memory: the picture
  `decode` gives takes 4 bytes a pixel, and a JPEG next to nothing more
  while it is read, unless it is progressive (up to 8 bytes a pixel more).
- PNG is read by rows inside too: a 12-megapixel photo in about 0.16 s (-O
  fast; libpng takes 0.27), in the memory of the picture and 0.2 MB more.
- PNG is written with Nox's own compressor (`std.compress`), in the
  smallest colour layout the pixels allow (a palette for 256 colours or
  fewer, grey, no opacity channel when all are opaque), each row with the
  filter libpng's heuristic picks. A 12-megapixel photo takes about 1.0 s
  at `.default` and 0.5 s at `.fast` (-O fast; Pillow with libpng and
  zlib's level 6 takes 3.9 s for a file that is 9 % larger). `png.begin`
  writes a few rows at a time to an `io.Writer`, in the memory of two rows
  and 0.6 MB, however large the picture is.
- WebP: lossless (every transform, colour cache, codes per tile) and lossy
  (VP8 key frames: both loop filters, segments, all partitions; chroma
  upsampled as libwebp's "fancy" upsampler), opacity beside lossy
  pictures (plain or lossless, with its filters), animations composed as
  libwebp's WebPAnimDecoder does. Pixel for pixel what libwebp gives, a
  1080p photo in about 16 ms, a lossless one in 57 (-O fast; libwebp 14 and
  50). VP8's tables come from libwebp (`image/LICENSE-libwebp`).
- WebP is written without loss (`webp.encode`): every pixel comes back, the
  colours of see-through ones too, which libwebp's tools change unless they are
  told not to. Photos come out as small as libwebp's default makes them, pages,
  drawings and icons up to a third smaller: 1080p in about 0.65 s (-O fast;
  libwebp 1.7), or 0.22 at `.fast` for 4 % more, and 12 megapixels in 3.2 s. It
  takes about 16 bytes a pixel while it works.
- TGA: palette, true colour and grey, 8 to 32 bits, run-length coded or
  not, any corner first; written run-length coded with a TGA 2 footer.
  Opacity is what the file says, 0 all over too; 32-bit files whose
  header has no opacity bits are opaque when those bytes are all 0.
  TGA has no magic number, so `decode` tries it last, when its header
  makes sense.
- ICO/CUR: PNG pictures and bitmaps with their masks (1 to 32 bits);
  `entries` lists the sizes; written with PNG pictures.
- Radiance HDR: run-length coded (new and old) and flat rows, any
  direction; written run-length coded.
- JPEG: baseline and progressive, any chroma subsampling (smoothly
  upsampled), restart markers, grey, YCbCr, RGB, CMYK and YCCK (Adobe's
  inverted ones too), turned upright by its EXIF orientation. Within 3
  levels of libjpeg's output (Pillow's), at the smaller sizes too, a
  12-megapixel photo in about 0.06 s (-O fast), a progressive one in 0.13,
  as libjpeg-turbo takes, or 0.03 s for one an eighth as wide. In grey
  (`u8`) it takes half the time: the file has the brightness by itself, and
  the colours aren't made. Not read: arithmetic coding, lossless and 12-bit
  JPEG.
  A file cut short gives what there is of its picture, as libjpeg does
  (the rest grey, or coarser in a progressive one); `jpeg.decode_whole`
  refuses it with `.truncated`.
- JPEG is written baseline, with the standard's tables at a `quality` of 1
  to 100 as libjpeg scales them and the colours at half size (4:2:0) or
  whole (`.chroma = .full`, 4:4:4: for coloured text and thin lines); a
  picture of greys without colours; opacity left out. Files are no bigger
  than libjpeg's and as near to the picture; 1080p in about 23 ms (-O
  fast).
- GIF: `decode` gives the first frame; `decode_frames` every frame as it
  is seen (disposal, transparency, interlacing, local palettes), with
  browsers' timing (a delay under 20 ms plays as 100 ms). A frame of
  800 x 600 takes about 1.1 ms (-O fast; Pillow 4).

## Sound

```nox
sound := import("codec/sound.nox");
clip := try sound.decode(a, try std.fs.read_file(s, a, "step.ogg"&));
defer clip mut&.drop(a);
// clip.rate, clip.channels, clip.samples: *mut []f32 (interleaved, -1 to 1)
file := try sound.wav.encode(a, clip&, .pcm16);                        // or .float32
```

A long one, such as a game's music, is better read a piece at a time. That
takes the file and one block of samples in memory (a 3-minute MP3: 14 MB
for the whole program, 65 MB with `decode`):

```nox
song := try sound.open(a, bytes);                   // any of the formats; bytes must stay
defer song mut&.drop();
try song mut&.seek(30 * u64.from(song.rate));       // half a minute in, exactly
n := try song mut&.read(out mut&[0..]);             // out: [1024]f32. n frames; fewer than fit: the end
// song.rate, song.channels, song.at (frames so far), song.frames: ?u64 (all of them, if the file says)
```

All the memory is taken by `open`, so `read` can run where sound must not
wait, as in a sound card's callback. After a `seek`, the samples are the ones
`decode` gives at that place. For Opus, whose decoder never quite forgets
what came before, they are as good as that from 80 ms on, which `seek`
decodes first. A `seek` in a 3-minute song takes about 0.1 ms in an MP3
and 2 to 4 ms in the others; `read` takes under 1 ms for 512 frames.

Ogg Vorbis comes out as libvorbis gives it (to float rounding on the
tests), about 800 times faster than real time for stereo at 44.1 kHz
(`-O fast`). Floor 0, which encoders stopped writing in 2001, follows
the specification but no file tests it.

MP3 (and MP2, and Layer I) is a port of [minimp3](https://github.com/lieff/minimp3)
(CC0, `sound/LICENSE-minimp3`) and gives its samples bit for bit: on the
test files and on the ISO conformance streams (Layers I, II and III,
free format, block switching, intensity stereo); 10,000 broken files
give samples or an error, never a crash. ID3 and APE tags are
skipped; the encoder delay and padding in a LAME/Xing tag are cut, so a
file is as long as what was encoded (as ffmpeg gives it). A stream that
goes from stereo to mono keeps its first frame's channels (where minimp3
stops). A 3-minute
192 kbps song decodes in about 170 ms (`-O fast`), as fast as minimp3's
C without its SIMD code.

Opus is a port of libopus 1.5.2's float decoder (BSD, `sound/LICENSE-libopus`)
and gives its samples bit for bit: speech (SILK, at 8 to 16 kHz inside),
music (CELT) and both at once (hybrid), frames of 2.5 to 60 ms and packets
of up to 120 ms, mono, stereo and multichannel streams (mapping families
0, 1, 2 and 255: 5.1, 7.1, ambisonics), the cross-fades and redundant
frames where a stream changes mode, lost packets (a packet of one byte, as
DTX writes, or none) concealed as libopus conceals them, the header's
output gain, the pre-skip and the end trimmed to the last granule. Sound
comes out at 48 kHz, the rate Opus works at. 26,000 broken files give
samples or an error, never a crash. A 3-minute stereo song at 128 kbps
decodes in about 0.5 s (`-O fast`), as fast as libopus's plain C.
Not read: the in-band FEC copies (only useful to a stream that knows a
packet is lost before the next one comes, not to a file) and the deep
learning concealment of libopus 1.5's optional DRED/LPCNet.

## Files that are damaged

A file that isn't what it says gives an error (`.truncated`, `.corrupt`,
`.unsupported`, ...: `e.describe()` says it in words) or what could be read
of it. It never ends the program or reads past its bytes: every decoder is
fuzzed (`tests/decoders_fuzz.nox`), and given huge sizes where a `usize`
has 32 bits, as in a page (`tests/sizes_test.nox`).

A small file can still ask for a large picture. `Limits` say how large, and
anything past them is `.too_large`, before memory is taken for it:

```nox
pic := try image.decode(a, upload, .{ .max_pixels = 4_000_000 });
clip := try sound.decode(a, upload, .{ .max_samples = 10 * 60 * 48_000 * 2 });
```

Without them it is 2^28 pixels or samples, a gigabyte. The frames of an
animation count together, and so do a sound's channels. `image.info` gives a
picture's size first, whatever it is. `tests/memory_test.nox` measures that the
decoders keep to it, and that running out of memory is an error like the
others.

## Layout

- `codec.nox`: both parts under one name.
- [`docs/design.md`](docs/design.md): why it is made this way, and what shows that it works.
- `examples/`: `convert.nox` turns a picture into another format or any sound into a WAV file, `loudness.nox` draws how loud a song is.
- `image.nox`, `image/`: codec.image (`types.nox`, `pixels.nox`, `colours.nox`, `png.nox`, `jpeg.nox`, `gif.nox`, `webp.nox` + `vp8l.nox` + `vp8l_write.nox` + `vp8.nox` + `vp8_tables.nox`, `qoi.nox`, `bmp.nox`, `tga.nox`, `ico.nox`, `hdr.nox`, `frames.nox`, `info.nox`, `exif.nox`, `resize.nox`).
- `sound.nox`, `sound/`: codec.sound (`types.nox`, `wav.nox`, `flac.nox`, `ogg.nox`, `vorbis.nox`, `mp3.nox` + `mp3_tables.nox`, `opus.nox` + `opus_range.nox` + `celt.nox` + `celt_tables.nox` + `silk.nox` + `silk_tables.nox`).
- `tests/image_test.nox`: every format against pictures written by Pillow and
  ImageMagick (JPEGs within 3 levels of Pillow's, GIF and WebP frames and
  loops, HDR within 3 levels of the floats read in Python), JPEGs cut
  short against djpeg's pictures and at every byte, JPEGs by rows and at
  smaller sizes against libjpeg's, what the
  encoders write read back (PNG in each colour layout, JPEG at each size
  around a unit, TGA, ICO and CUR hot spots, HDR within RGBE's precision),
  and all of it on four threads at once (`tests/make_images.py` makes
  them; `--check` has Pillow read back what the test wrote).
- `tests/sound_test.nox`: WAV and FLAC files written by ffmpeg (`tests/sounds/`)
  against the samples Python's `wave` module reads (the `.f32` files), 32-bit
  FLACs whose channels' difference has 33 bits (`tests/make_flac.py`), Ogg
  Vorbis files (libvorbis at q0 and q4, 5.1, and ffmpeg's own encoder)
  against libvorbis's output, MP3s from LAME (MPEG-1, 2, 2.5; joint, plain,
  mono, VBR, no tag) and MP2s against ffmpeg's (the `.s16` files;
  `tests/make_mpeg_audio.py` makes them), Opus files from libopus (each
  mode, 2.5 to 60 ms frames, mono, stereo, 5.1, lost packets, an output
  gain, modes switching) against libopus 1.5.2's output (`tests/make_opus.py`
  with `tests/opus_ref.c`), an MP3 between ID3 tags, a WAV round trip, and
  each format read in pieces and after jumps, against `decode`.
- `tests/decoders_fuzz.nox`: damaged files for every decoder of codec.image and
  codec.sound: those one failed on before (`tests/testdata/fuzz/`), and with
  `nox test tests/decoders_fuzz.nox --fuzz=1m --filter flac` a minute of new ones.
- `tests/pixels_test.nox`: every kind of pixels: 16-bit PNGs of each colour
  type against what ImageMagick reads, a JPEG's brightness against libjpeg's,
  each kind made of each other by its definition, all 65,536 values there and
  back, written, by rows and resized.
- `tests/colours_test.nox`: photos and pictures with colour profiles against
  littleCMS, within a level, and PNGs that say their colours in other ways
  against the published matrices and curves (`tests/make_colours.py`).
- `tests/exif_test.nox`: what cameras write, in files made by Pillow and in ones
  with values that say nothing, and written, which Pillow and exifread read
  (`tests/make_exif.py`, `--check`).
- `tests/frames_test.nox`: animations one frame at a time against all frames
  at once, cut short, and played again.
- `tests/webp_test.nox`: WebPs written and read again: every size up to 18 x 18,
  palettes of each kind, photos, noise, opacity, the largest sizes, and pictures
  that the fuzzer makes up; Pillow reads one back (`make_images.py --check`).
- `tests/memory_test.nox`: the memory that decoding takes, of files made to ask
  for much, and every decoder and encoder with an allocator that runs out.
- `tests/sizes_test.nox`: files whose sizes are made huge numbers in turn,
  natively and as `wasm32-wasi` (with wasmtime).

From the repository's root:

```sh
nox run tests/image_test.nox
nox run tests/sound_test.nox
nox test tests/decoders_fuzz.nox
nox test tests/pixels_test.nox
nox test tests/colours_test.nox
nox test tests/exif_test.nox
nox test tests/frames_test.nox
nox test tests/webp_test.nox
nox test tests/memory_test.nox
nox run -O safe tests/sizes_test.nox
```

## Licence

MIT, as Nox. Ported parts keep their own: VP8's tables from libwebp (BSD,
`image/LICENSE-libwebp`), MP3 from minimp3 (CC0, `sound/LICENSE-minimp3`),
Opus from libopus (BSD, `sound/LICENSE-libopus`): see [THIRD_PARTY.md](THIRD_PARTY.md).
