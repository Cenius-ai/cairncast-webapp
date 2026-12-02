# CairnCast — complete Full-stack app command-line tool example app

**CairnCast** is Apache-2.0-licensed and fully open-source: a command-line tool written in Full-stack app that you can run, modify, and ship commercially without restrictions. CairnCast is a single-file, standard-library-only Python command-line tool for logging stacked-stone balance builds. Grab CairnCast from this repo and self-host it, or [remix it on cenius.ai](https://cenius.ai/marketplace/p/cairncast?ref=gh&utm_campaign=cairncast-webapp) — the platform grants full rebrand rights on every change.


[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE) ![Stack](https://img.shields.io/badge/Stack-Full--stack%20app-3b82f6) [![Built with cenius.ai](https://img.shields.io/badge/Built%20with-cenius.ai-8b5cf6)](https://cenius.ai)

[![Open in cenius.ai](https://img.shields.io/badge/▶%20Open%20%26%20edit%20in-cenius.ai-8b5cf6?style=for-the-badge)](https://cenius.ai/marketplace/p/cairncast?ref=gh&utm_campaign=cairncast-webapp)

> **▶ [Open & edit in cenius.ai](https://cenius.ai/marketplace/p/cairncast?ref=gh&utm_campaign=cairncast-webapp)** — one click to an editable workspace: describe changes in plain English, get an instant preview, one-click deploy and host. Modifications made on the platform come with full rebrand & relicense rights.

_Local clone? See [Quick start](#quick-start) below. cenius.ai is the zero-setup path._

## Demo

![CairnCast demo — command-line tool built with Full-stack app](.github/media/hero.gif)

▶ **[Watch the full demo video](https://cenius.ai/marketplace/p/cairncast?ref=gh&utm_campaign=cairncast-webapp)** — the complete walkthrough, playing on the project's cenius.ai page · [MP4 file](.github/media/demo.mp4)

## Screenshots

<img src=".github/media/shot-1.png" width="32%" alt="CairnCast command-line tool screenshot 1"/> <img src=".github/media/shot-2.png" width="32%" alt="CairnCast command-line tool screenshot 2"/>

## Quick start

```bash
./install.sh   # installs dependencies + seeds demo data
```

See [`INSTALL.md`](INSTALL.md) for full setup and usage instructions.

## Features

- Log a build
- Wind condition recorder
- Stability rating per build
- List and inspect builds
- Local JSON persistence
- Delete a build
- Clean minimal CLI presentation

## Architecture

The repository contains 26 files of Full-stack app source, organised under `tests/`. Dependency management and data seeding are both handled by `./install.sh` — run it once, then start the server. See [`INSTALL.md`](INSTALL.md) for complete setup instructions.

## Usage guide

Every transcript below is real output from the delivered tool (sandbox dates
and paths stand in for yours). `python3 cairncast.py` and `cairncast` are
interchangeable; the console-script form is shown here.

### Log a build

`add` asks for each field in turn, validates it, and only writes to the log once
every field has passed.

```console
$ cairncast add
name: Balanced arch
stones: 9
notes (optional): stacked at slack water on the granite shelf
wind speed km/h: 12
gust km/h (optional): 18
direction [N/NE/E/SE/S/SW/W/NW/calm] (calm): nw
saved build #1: Balanced arch - wind 12 km/h NW, gust 18
```

The confirmation line carries the new id, the name and the recorded wind, and
the build is already on disk when it prints.

#### Validation

Each prompt re-asks with a plain-language reason instead of saving anything
half-built. Nothing is written until every field passes.

```console
$ cairncast add
name:
name must not be blank - type a name for the build
name: Tower of three
stones: many
stones must be a whole number of 1 or more (got 'many')
stones: 3
notes (optional):
wind speed km/h: 10
gust km/h (optional): 5
gust must be at least the sustained wind speed (10 km/h), got 5 km/h
gust km/h (optional): 14
direction [N/NE/E/SE/S/SW/W/NW/calm] (calm):
saved build #2: Tower of three - wind calm, 10 km/h, gust 14
```

A bare Enter on the direction prompt records `calm`; a bare Enter on the gust
prompt records no gust.

#### Without prompts

Any field you pass as a flag skips its prompt. To run fully unattended, pass
them all — `--notes ''` and `--gust ''` record nothing:

_Full guide: [`USAGE.md`](USAGE.md)_

## FAQ

### How do I run CairnCast on my own server?

Pull the repo, run `./install.sh`, and you are up — the script installs packages and pre-seeds the database. [`INSTALL.md`](INSTALL.md) covers any platform-specific tweaks.

### Is CairnCast editable without a developer?

Open it on [cenius.ai](https://cenius.ai/marketplace/p/cairncast?ref=gh&utm_campaign=cairncast-webapp) and describe the changes you want in plain English — the platform modifies the app and gives you a new, downloadable build.

### What is CairnCast built with?

CairnCast is a Full-stack app application — and this repository holds the complete, runnable source, not a stripped-down sample. Highlights include local JSON persistence.

### Does the CairnCast license allow commercial use?

Yes. The code is Apache-2.0-licensed — use it, modify it, and ship it commercially. See [LICENSE](LICENSE).

### Can I rebrand or white-label CairnCast?

Absolutely. [Open it on cenius.ai](https://cenius.ai/marketplace/p/cairncast?ref=gh&utm_campaign=cairncast-webapp) and remix it there — platform modifications come with full rebrand and relicense rights over your derivative, so the result is entirely yours.

## License & rebranding

Released under the [Apache License 2.0](LICENSE) (© 2026 Cenius AI) — free for personal and commercial use. The Cenius name/logo are trademarks (see NOTICE).

**Need a customized version?** [Remix this app on cenius.ai](https://cenius.ai/marketplace/p/cairncast?ref=gh&utm_campaign=cairncast-webapp) — modifications made on the platform come with **full rebrand & relicense rights** over your derivative.

## Built with cenius.ai

This entire application — code, design, seeded demo data — was generated on **[cenius.ai](https://cenius.ai)** from a plain-English description.

- 🚀 [Build your own app on cenius.ai](https://cenius.ai)
- 🎛️ [Remix CairnCast on the marketplace](https://cenius.ai/marketplace/p/cairncast?ref=gh&utm_campaign=cairncast-webapp) — open it in a workspace, prompt for changes, and ship your own version.

More open-source apps: [the Cenius-ai catalog](https://github.com/Cenius-ai) · [showcase index](https://github.com/Cenius-ai/showcase)
