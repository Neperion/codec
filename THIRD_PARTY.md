# Third-party code

codec is MIT-licensed ([LICENSE](LICENSE)). These parts come from elsewhere
and keep their own licences, whose texts are beside them. A program that
holds the first two must reproduce their notices in its documentation.

| Part | From | Licence |
|---|---|---|
| VP8's tables (`image/vp8_tables.nox`) | [libwebp](https://chromium.googlesource.com/webm/libwebp) | BSD, 3 clauses (`image/LICENSE-libwebp`) |
| Opus (`sound/opus.nox`, `opus_range.nox`, `celt.nox`, `celt_tables.nox`, `silk.nox`, `silk_tables.nox`) | [libopus](https://opus-codec.org) 1.5.2 | BSD, 3 clauses (`sound/LICENSE-libopus`) |
| MP3 and MP2 (`sound/mp3.nox`, `mp3_tables.nox`) | [minimp3](https://github.com/lieff/minimp3) | CC0: no notice needed (`sound/LICENSE-minimp3`) |

The files in `tests/` were made for this library by the scripts beside them.
