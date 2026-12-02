# Installing CairnCast

CairnCast is a single Python file. There is nothing to build, no database to
create and no configuration file to write. Everything below is optional —
`python3 cairncast.py --help` already works on a bare checkout.

## Prerequisites

| Requirement | Notes |
| --- | --- |
| Python 3.8+ | `python3 --version`. Any stock CPython install; the interpreter is the only system prerequisite. |
| A writable home directory | The log is written to `~/.cairncast/builds.json` (or `$CAIRNCAST_HOME`). |

No system packages, no compilers, no virtualenv, no network access at runtime.

## 1. Install (optional)

```console
$ bash install.sh
```

Installs, with pip only, then exits:

1. an upgrade of `pip`, `setuptools` and `wheel` (skipped with a warning if you
   are offline — it is not required),
2. `requirements.txt` (just `pytest`, the test runner),
3. the `cairncast` console script in editable mode, so you can type `cairncast`
   instead of `python3 cairncast.py`,
4. an import self-check.

Re-running it is safe and idempotent.

If you would rather not install anything, skip this step entirely and use
`python3 cairncast.py …` (or `./cairncast.py …` on macOS/Linux, the file is
executable and carries a shebang).

## 2. Run

```console
$ python3 cairncast.py --help
$ python3 cairncast.py add
$ python3 cairncast.py list
```

With the console script installed the same commands are `cairncast --help`,
`cairncast add`, `cairncast list`, …

The first `add` creates `~/.cairncast/` and the JSON log. Nothing is created
before that: a missing log is an empty log.

## 3. Optional demo data

```console
$ python3 seed.py
seeded 5 example builds into /home/you/.cairncast/builds.json
$ python3 cairncast.py list
```

`seed.py` is idempotent: if the log already holds any build it writes nothing
and says so. To seed a throwaway log instead of your own:

```console
$ CAIRNCAST_HOME=/tmp/cairncast-demo python3 seed.py
```

## 4. Demo run

```console
$ bash demo.sh
```

Exercises every subcommand and every error path against a temporary log.

## 5. Tests

```console
$ python3 -m pip install -r requirements.txt
$ python3 -m pytest
```

## Removing CairnCast

Delete `cairncast.py`, and delete `~/.cairncast/` if you also want to remove the
log. If you ran `install.sh`, `python3 -m pip uninstall cairncast` removes the
console script.
