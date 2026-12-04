#!/bin/sh
# The whole example from nothing, with every check.   sh dance/example/run.sh [film]        film: also the invented phone film and its tools (about 5 min more)
# Stops at the first check that finds a problem.
set -e
cd "$(dirname "$0")/.."
python3 example/make_click.py
python3 table.py example
python3 apart.py example                                  # room for everybody's feet in the view from above
python3 check_steps.py example
for w in A B C; do python3 feet.py example $w; python3 check_feet.py example $w; done
python3 feet.py example B --bars 5-6 --speed 0.75; python3 check_feet.py example B --bars 5-6 --speed 0.75
python3 floor.py example; python3 check_floor.py example
python3 options.py example B --bars 5-6 --option "two quick turns=B.txt" --option "one slow turn=B option 2.txt" --with A --speed 0.75
python3 hold_phone.py example A 3:2
python3 small_copy.py "example/A's feet, Example dance.mp4" 3
[ "$1" = film ] || exit 0
python3 example/make_film.py
python3 footage/sync.py example
python3 footage/stabilise.py example
python3 footage/people.py example tracks
python3 footage/people.py example name
python3 footage/strip.py example; python3 footage/check_strip.py example
python3 footage/strip.py example --film; python3 footage/check_strip.py example --film
python3 footage/against_table.py example
python3 footage/sheet.py example 5:1 7:1 example/work/film/sheet.jpg --who A
python3 example/check_film.py
