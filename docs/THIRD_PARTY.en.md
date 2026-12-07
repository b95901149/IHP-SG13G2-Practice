# Third-party content and copyright

> English translation of the Chinese original (THIRD_PARTY.md), made with Claude. If anything differs, the Chinese version is authoritative.

Principle: **third-party content that cannot or should not go into this repo is never included; only a link is given.**

| Item | In this repo? | Where to get it (link) |
|---|---|---|
| IHP Open PDK (SG13G2 models, rule decks, symbols, test circuits) | No | https://github.com/IHP-GmbH/IHP-Open-PDK (Apache-2.0); for installation steps see [INSTALL.en.md](INSTALL.en.md) |
| Xschem | No | https://xschem.sourceforge.io/ (GPL-2.0) |
| ngspice | No | https://ngspice.sourceforge.io/ (modified BSD; some components under other free licenses) |
| KLayout | No | https://www.klayout.de/ (GPL-3.0) |
| ciel | No | https://github.com/fossi-foundation/ciel (Apache-2.0) |
| Narration audio (planned) | No | AI-synthesized speech later; the videos will be on YouTube |

The figures, data and netlists in this repo are results produced by the author and Claude using the public tools above. Licenses are as announced by each project; if you find anything that should not be public, please open an Issue and I will remove it immediately.

## Local documentation index (RAG)

`rag/` builds a private search index (SQLite FTS5 + optional embeddings) from the IHP PDK documentation: the Sphinx source of ihp-open-pdk-docs (Apache-2.0) and the docs/PDFs of IHP-Open-PDK (Apache-2.0). Raw sources and the built index stay out of git (`rag/sources/`, `rag/index/`); only the scripts and `rag/manifest.json` are committed. See [rag/README.md](../rag/README.md).
