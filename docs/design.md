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
progressive JPEG and an interlaced PNG are the exceptions: their parts come
one over the other, so `open` holds the coefficients or the picture.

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

**The pixels say what is kept.** A picture is an `ImageOf(T)`, and `decode_as`
takes the `T`: 16 bits for a height map, floats for light. Many libraries give
whatever the file happens to have, and a program that was tried with 8-bit
files fails on the first other one, or give 8 bits always, and a height map
becomes steps. Here the type is the program's choice, every file can be read
into every one, and the common one has the short name. Floats are always
linear light and whole numbers always sRGB, so nobody adds up the wrong
one. *Shown by* `tests/pixels_test.nox`.

**Colours come out right without asking.** Most decoders hand over a file's
numbers and leave its colour profile to the program, and most programs forget
it: photos of every iPhone since 2016 are pale there. Here `decode` reads the
profile and gives sRGB, which is what a screen, a GPU's texture and every other
picture in the program are. It costs nothing for a file that is sRGB already
(nearly all), and 5 ns a pixel for one that isn't: under a third of littleCMS's
time. Numbers that aren't colours have pixels of their own, `[4]u8`, instead of
an option that is easy to forget. Read are the profiles of three colours and
three curves, which cameras, phones and screens have; one that is damaged or a
printer's changes nothing, and is no error, as in browsers. *Shown by*
`tests/colours_test.nox`, against littleCMS.

**What a photo says is kept by asking, and typed.** `image.exif` gives the
fields people use, not a table of numbered tags: seconds, millimetres, degrees
with their sign, a date. The camera's clock is no moment in time, as most files
don't say its offset from UTC, so `taken.moment()` is null then instead of a time
that is hours off. Values that cameras write for "unknown" (a fraction over 0, the
year 0, a receiver without a place) are null too. `encode` writes only what it is
given, and from the same fields: no makers' notes that break when they are moved,
no preview of the photo before it was cropped, no home address in an
upload. *Shown by* `tests/exif_test.nox`.

**Writing takes rows too.** `image.png.begin` writes to an `io.Writer` as the
rows come, and `image.png.encode` is the same writer given all of them. What a
file holds (colours or grey, opacity or not) is said at the start then, as
only `encode` can look at every pixel first. *Shown by* `tests/memory_test.nox`:
the same file however many rows come at a time, and the same memory for one row
as for two thousand.

**Without loss means every pixel.** `image.webp.encode` keeps the colours of
see-through pixels too. Other writers put black there, since nobody sees them and
the file gets smaller, until a game makes a texture smaller and its leaves get dark
edges. Which of WebP's ways suits a picture is found by looking at it (a palette,
predictors, or neither), not by a preset that the program has to pick, and each
level is judged by the size of real photos, pages and icons beside libwebp's.
*Shown by* `tests/webp_test.nox`: every size up to 18 x 18, and pictures that a
fuzzer makes up.

**An animation is one picture that changes.** `image.frames` gives each frame
as the whole picture to show, so nobody has to know how GIF and WebP clear and
blend, which is where players differ from browsers. The frames share one
picture's memory: all of them at once take a gigabyte for ten seconds of a
screen, and that is only there for who asks for it (`decode_frames`). Each
says which part it changes, so that the rest needn't go to the GPU again.
*Shown by* `tests/frames_test.nox`, and the memory for a thousand frames in
`tests/memory_test.nox`.

## Files that lie

**A damaged file gives what could be read, then an error.** It never panics
or reads past its bytes. *Shown by* `tests/decoders_fuzz.nox`, whole and in
pieces with jumps; Ogg pages get their checksums made right again, so that
the damage reaches the decoders behind them.

**What a file claims costs nothing until it is checked.** Every `decode` takes
`Limits`, and refuses a file that asks for more before it takes memory. The
size in a file's header isn't enough to go by: a PNG of a few megabytes
can hold gigabytes of zeros for a picture of one pixel, and a GIF of a few
kilobytes a thousand frames of a whole screen each. So a PNG's data are
decompressed only as its rows are made, frames count together, and a file with
too few bytes for its size is refused by that alone. *Shown by*
`tests/memory_test.nox`, which measures the memory, and `tests/sizes_test.nox`,
also where a `usize` has 32 bits.

**Running out of memory is an error like the others.** It leaves nothing
behind, and never passes for a damaged file. *Shown by* `tests/memory_test.nox`,
which lets decoders and encoders run out at each of their allocations.

**An error keeps its words.** `e.describe()` says what the file does wrong.

## What a program holds

**The better way is the easy one.** `image.thumbnail` reads a JPEG at a
fraction of its size by itself, four times as fast as reading the whole photo
and resizing it. Where that is an option of the decoder, a program has to
know about it.

**The formats are the ones the program names.** `image.png.decode` brings
PNG and nothing else, `image.decode` every format. There is no list to
register a decoder in, or to forget to take one out of. A program that only
reads PNG is 61 KB (`-O small`; 24 of them are for colour profiles), one with
every picture format 159 KB.

**No settings outside the call.** Nothing global changes what a call does,
so any number of threads can read at once. *Shown by* the last part of
`tests/image_test.nox`.

**Nox alone.** The decoders are the same on every system and in a page, and
give the same pixels and samples there. Formats under patents that are
still sold (H.264, HEVC, AAC) will come from the operating system only.

## Not there yet

- JPEG and PNG are read by rows, and PNG is written so; the other picture
  formats are read and written whole.
- The file itself is in memory while it is read.
- Profiles that are tables (printers', and those of CMYK JPEGs) are not read, nor
  HLG and the profiles of animations: such files count as sRGB. HDR pictures as
  8 or 16 bits lose what is brighter than white; nothing is toned down for it.
