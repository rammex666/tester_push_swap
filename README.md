# push_swap tester

A visual Python tester for `push_swap` and the bonus `checker`.
It checks error handling, sort correctness and operation counts, and can
animate stacks A and B in the terminal.

## Requirements

- Python 3.8+ (no external dependencies)
- A terminal with ANSI 256-color support for colored output
  (`NO_COLOR=1` disables colors)

## Quick start

From the project root:

```sh
python3 tester/tester.py
```

The script runs `make` then `make bonus` before testing
(skip this with `--no-build`).

## Test suite

```sh
python3 tester/tester.py                 # all tests
python3 tester/tester.py -n 50           # 50 runs per size (default: 20)
python3 tester/tester.py --only 100      # a single section
```

Sections available for `--only`:

| Section   | Content |
|-----------|---------|
| `errors`  | Invalid arguments: non-numeric, duplicates, `int` overflow, empty strings, unknown flag… Expected: `Error\n` on stderr, nothing on stdout. |
| `small`   | Edge cases (no arguments, already sorted → 0 ops, 2 elements, `INT_MIN`/`INT_MAX`, `"3 2 1"` as a single string) and **every permutation** of 3, 4 and 5 numbers. |
| `100`     | `-n` runs of 100 random numbers. |
| `500`     | `-n / 2` runs of 500 random numbers. |
| `flags`   | 100 numbers with `--simple`, `--medium`, `--complex`, `--adaptive`. |
| `checker` | Bonus `checker` tests (OK / KO / Error) and agreement between `push_swap \| checker` and the Python simulation. |

Every `push_swap` output is replayed by a Python simulator: stack A must be
sorted and stack B empty at the end.

### Grading thresholds

| Size | Excellent | Good    | Pass    | Fail     |
|------|-----------|---------|---------|----------|
| 100  | < 700     | < 1500  | < 2000  | ≥ 2000   |
| 500  | < 5500    | < 8000  | < 12000 | ≥ 12000  |

For small sizes, the tester recommends at most 3 operations for 3 numbers and
12 for 4 or 5 numbers (yellow warning above that).

### When a test fails

The final summary lists each failure with the command to reproduce it.
The last failing input from a random test is saved to `tester/last_fail.txt`:

```sh
./push_swap $(cat tester/last_fail.txt)
```

The script exits with `0` if everything passes, `1` otherwise.

Note: the `"3 2 1"` single-string case only shows a warning if it fails; it
does not count toward the test total.

## Visualizer

Animates stacks A and B one operation at a time (bars colored by each value's
rank).

```sh
python3 tester/tester.py visu 5 3 8 1 2       # given numbers
python3 tester/tester.py visu -r 20           # 20 random numbers
python3 tester/tester.py visu -r 10 --step    # step by step (Enter)
python3 tester/tester.py visu -r 50 -d 0.05   # 0.05 s per operation
python3 tester/tester.py visu 3 2 1 --ops ops.txt   # replay an ops file
```

| Option         | Effect |
|----------------|--------|
| `-r N`         | Generate N distinct random numbers. |
| `-d SECONDS`   | Delay between operations (default scales with the op count). |
| `--step`       | Advance one operation each time you press Enter. |
| `--ops FILE`   | Read operations from a file instead of running `push_swap`. The starting numbers must still be given. |

`Ctrl+C` exits the animation. At the end, the `OK`/`KO` verdict and the
operation count are shown (plus the grade for 100 and 500 numbers).

## Global options

These go **before** the subcommand (`visu`).

| Option              | Default        | Effect |
|---------------------|----------------|--------|
| `--push-swap PATH`  | `./push_swap`  | Binary under test. |
| `--checker PATH`    | `./checker`    | Checker binary under test. |
| `--timeout SEC`     | `3`            | Max time per run (beyond that: `TIMEOUT`, likely an infinite loop). |
| `--no-build`        | —              | Don't run `make` / `make bonus` first. |
| `-n N`              | `20`           | Number of runs per size. |
| `--only SECTION`    | —              | Run a single section. |

Example:

```sh
python3 tester/tester.py --no-build --timeout 10 -n 100 --only 500
```
