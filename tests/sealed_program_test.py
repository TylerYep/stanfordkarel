"""Tests for sealed programs."""

from __future__ import annotations

import pytest

from stanfordkarel.karel_executor import execute_student_program
from stanfordkarel.karel_program import KarelProgram
from stanfordkarel.sealed_program import load_sealed_main, seal_program, unseal_program
from stanfordkarel.student_code import StudentCode

SOURCE = "def main():\n    move()\n    put_beeper()\n    paint_corner(RED)\n"
WORLD = "Dimension: (3, 1)\nKarel: (1, 1); east\nBeeperBag: INFINITY"


def test_round_trip() -> None:
    token = seal_program(SOURCE)
    assert token.startswith("KS1.")
    assert "move" not in token
    assert unseal_program(token) == SOURCE


def test_tokens_differ_each_time() -> None:
    assert seal_program(SOURCE) != seal_program(SOURCE)


def test_damaged_token_is_rejected() -> None:
    token = seal_program(SOURCE)
    damaged = token[:-4] + ("AAAA" if not token.endswith("AAAA") else "BBBB")
    with pytest.raises(ValueError, match="damaged"):
        unseal_program(damaged)
    with pytest.raises(ValueError, match="Not a sealed"):
        unseal_program("not a token")


def test_sealed_main_runs() -> None:
    main = load_sealed_main(seal_program(SOURCE))
    karel = KarelProgram(world_text=WORLD)
    assert execute_student_program(StudentCode(main_func=main), karel)
    assert (karel.avenue, karel.street) == (2, 1)
    assert karel.world.beepers == {(2, 1): 1}
    assert karel.world.corner_colors[2, 1] == "Red"
