# Design

Why codec is made the way it is: each choice, the mistake it avoids, and
what shows that it holds.

## Reading in pieces

**You ask for the next rows or samples, and get them.** `rows` and `read`
fill what they are given and say how much came. There is nothing to feed,
drain or flush, which is where programs around FFmpeg's send-and-receive
decoders go wrong. `image.decode` and `sound.decode` are the same readers,
read to the end, so there is one decoder to test for each format.
*Shown by* `tests/image_test.nox` and `tests/sound_test.nox`: rows and pieces
of many sizes against the whole.

**Memory is taken by `open`, never while reading.** A reader's memory
doesn't grow with the file, and `read` can run in a sound card's callback. A
progressive JPEG is the exception: its parts come one over the other, so
`open` holds its coefficients.

**A place in a song is exact.** `seek` goes to a frame, not near it: the
reader goes back as far as the format's memory of earlier sound reaches (an
MP3's two frames and bit reservoir, a Vorbis block, Opus's 80 ms) and drops
what comes before. Many libraries stop at the nearest packet, and loops then
click. *Shown by* the jumps in `tests/sound_test.nox`, compared sample by
sample.

**Smaller is cheaper.** A JPEG at a half, a quarter or an eighth is made so
from its coefficients, and each pixel is the average of those it stands
for, as libjpeg does it, so edges don't ring. *Shown by* the references in
`tests/images/`, within 2 levels of libjpeg's.

## Files that lie

**A damaged file gives what could be read, then an error.** It never panics
or reads past its bytes. *Shown by* `tests/decoders_fuzz.nox`, whole and in
pieces with jumps; Ogg pages get their checksums made right again, so that
the damage reaches the decoders behind them.

**Sizes are checked before memory is asked for.** `image.info` gives a
picture's size from its first bytes, and no picture may have more than 268
million pixels. *Shown by* `tests/sizes_test.nox`, also where a `usize` has
32 bits.

**An error keeps its words.** `e.describe()` says what the file does wrong.

## What a program holds

**The formats are the ones the program names.** `image.png.decode` brings
PNG and nothing else, `image.decode` every format. There is no list to
register a decoder in, or to forget to take one out of. A program that only
reads PNG is 29 KB (`-O small`), one with every picture format 120 KB.

**No settings outside the call.** Nothing global changes what a call does,
so any number of threads can read at once. *Shown by* the last part of
`tests/image_test.nox`.

**Nox alone.** The decoders are the same on every system and in a page, and
give the same pixels and samples there. Formats under patents that are
still sold (H.264, HEVC, AAC) will come from the operating system only.

## Not there yet

- Only JPEG is read by rows; the other picture formats are read whole.
- The file itself is in memory while it is read.
- 16-bit PNGs come out as 8 bits, and colour profiles are not read.
- The limit on a picture's size can't be changed by the call.
- JPEG takes about twice libjpeg-turbo's time.
