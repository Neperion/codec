# Contributing to codec

What helps most is **a file that codec reads wrong**, or can't read and
another program can. Open an issue with the file, or say which program wrote
it. (A file that makes codec panic or take too much memory: see
[SECURITY.md](SECURITY.md).)

## A change

codec follows [what a Nox library promises](https://github.com/Neperion/nox/blob/main/docs/reference/libraries.md)
and its own [design](docs/design.md). For a new format or a change to how
the library is called, please open an issue first.

- Everything is in Nox alone, and reads like the rest.
- A decoder checks what a file claims before it takes memory for it, takes
  `Limits`, and gives an error for a damaged file. It gets a fuzz test in
  `tests/decoders_fuzz.nox` and lines in `tests/memory_test.nox`.
- What it gives is compared with a well-known library's output. The scripts
  in `tests/` that make these files say how.
- A change for speed says what it was measured with, before and after.

Contributions written with AI tools are welcome on
[Nox's terms](https://github.com/Neperion/nox/blob/main/CONTRIBUTING.md#ai-written-contributions):
say so, understand what you send, and test it.

## Tests

With `nox` on the `PATH`, from this folder:

```sh
nox run tests/image_test.nox
nox run tests/sound_test.nox
nox test tests/decoders_fuzz.nox
nox test tests/frames_test.nox
nox test tests/memory_test.nox
nox run -O safe tests/sizes_test.nox
nox run ../nox/tools/library.nox          # comments, format, warnings (with a checkout of Nox beside)
```

New damaged files for a decoder you changed, for a minute:

```sh
nox test -O safe tests/decoders_fuzz.nox --fuzz=1m --filter png
```
