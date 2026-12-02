# Using CairnCast

Every transcript below is real output from the delivered tool (sandbox dates
and paths stand in for yours). `python3 cairncast.py` and `cairncast` are
interchangeable; the console-script form is shown here.

## Log a build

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

### Validation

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

### Without prompts

Any field you pass as a flag skips its prompt. To run fully unattended, pass
them all — `--notes ''` and `--gust ''` record nothing:

```console
$ cairncast add --name 'Slate triangle' --stones 3 \
    --notes 'Three slate plates, one contact point each' \
    --wind 18 --gust 26 --direction SE
saved build #3: Slate triangle - wind 18 km/h SE, gust 26

$ cairncast add --name 'Chalk spine' --stones 5 --notes '' --wind 0 --gust '' --direction calm
saved build #4: Chalk spine - wind calm
```

A flag with a bad value fails immediately with exit code 1 and writes nothing:

```console
$ cairncast add --name 'Bad gust' --stones 3 --notes '' --wind 10 --gust 5 --direction NW
error: gust must be at least the sustained wind speed (10 km/h), got 5 km/h
$ echo $?
1
```

## Read the log

```console
$ cairncast list
  id  name                      stones  wind                        rating  date
----  ------------------------  ------  --------------------------  ------  ----------
   4  Chalk spine                    5  calm                              —  2026-12-02
   3  Slate triangle                 3  18 km/h SE, gust 26              —  2026-12-02
   2  Tower of three                 3  calm, 10 km/h, gust 14           —  2026-12-01
   1  Balanced arch                  9  12 km/h NW, gust 18              —  2026-12-01

no builds rated yet - rate one with `cairncast rate <id> <1-5>`
```

Newest build first. Names longer than the column are shortened with `…`; the
full name is always available in `show`. An empty log is one line:

```console
$ cairncast list
no builds yet - log your first one with `cairncast add`
```

## Inspect one build

```console
$ cairncast show 1
build #1: Balanced arch

id         1
name       Balanced arch
stones     9
notes      stacked at slack water on the granite shelf
wind       12 km/h
gust       18 km/h
direction  NW
rating     —
created    2026-12-01T19:04:11+00:00
```

An unknown id is an error, on stderr, exit 1:

```console
$ cairncast show 99
error: no build #99
$ echo $?
1
```

## Rate a build

The stability rating is a whole number from 1 (fell over immediately) to 5
(barely moved). Rating an unrated build:

```console
$ cairncast rate 3 4
build #3 rated 4/5
```

Changing it later shows the change:

```console
$ cairncast rate 3 2
build #3 rated 2/5 (4 → 2)
```

Rating a build to the score it already has changes nothing and says so:

```console
$ cairncast rate 3 2
build #3 already rated 2/5 - nothing changed
```

Out-of-range or non-numeric scores are refused without touching the log:

```console
$ cairncast rate 3 9
error: rating must be a whole number from 1 to 5 (got '9')
$ cairncast rate 3 good
error: rating must be a whole number from 1 to 5 (got 'good')
$ echo $?
1
```

Once something is rated, `list` reports the mean over the rated builds only:

```console
$ cairncast list
  id  name                      stones  wind                        rating  date
----  ------------------------  ------  --------------------------  ------  ----------
   4  Chalk spine                    5  calm                              5  2026-12-02
   3  Slate triangle                 3  18 km/h SE, gust 26               2  2026-12-02
   2  Tower of three                 3  calm, 10 km/h, gust 14           —  2026-12-01
   1  Balanced arch                  9  12 km/h NW, gust 18               4  2026-12-01

3 of 4 builds rated, mean stability 3.7
```

## Delete a build

```console
$ cairncast delete 2
delete build #2 "Tower of three"? [y/N] y
deleted build #2: Tower of three
```

Answering `n` (or anything else) keeps the build and still exits 0:

```console
$ cairncast delete 2
delete build #2 "Tower of three"? [y/N] n
cancelled - build #2 kept
```

`--yes` skips the prompt for scripts:

```console
$ cairncast delete 2 --yes
deleted build #2: Tower of three
```

Ids are never reused: after deleting #2 the next build becomes #5.

## Broken log file

If the JSON is truncated or hand-edited into something unreadable, every
subcommand names the file and suggests moving it aside — no traceback:

```console
$ cairncast list
error: /home/you/.cairncast/builds.json is not valid JSON (Expecting value at line 1 column 27)
hint: move the file aside to start a fresh log, for example:
        mv '/home/you/.cairncast/builds.json' '/home/you/.cairncast/builds.json.bak'
$ echo $?
1
```

## Piping

Results go to stdout; prompts, confirmations of deletion and errors go to
stderr. There is no colour, ever, so redirection keeps the columns:

```console
$ cairncast list > builds.txt
$ grep 'km/h' builds.txt | wc -l
3
```

Usage errors — an unknown subcommand, an unknown flag, a missing argument — are
printed by argparse to stderr with exit code 2:

```console
$ cairncast frobnicate
usage: cairncast [-h] [--version] {add,list,show,rate,delete} ...
cairncast: error: argument command: invalid choice: 'frobnicate' (choose from 'add', 'list', 'show', 'rate', 'delete')
$ echo $?
2
```

## Where the data lives

`~/.cairncast/builds.json`, or `$CAIRNCAST_HOME/builds.json` if you set that
variable. It is plain JSON — back it up by copying it, move it aside to start a
fresh log, or hand-edit a typo in a name (the next `cairncast` command
validates what it reads and repairs a stale `next_id`).
