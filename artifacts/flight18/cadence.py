"""Run from project root with PyBoy 2.7 and the matching Flight 18 debug files.
Only the control trial changes emulator RAM. Neither trial writes a save.
"""
import csv
import io
from pathlib import Path
import re
import sys
from pyboy import PyBoy

rom = "build/rom/starship-catch.gb"
debug = Path(rom + ".debug")
base = int(re.search(r"DEF _script_memory 0x(\w+)", (debug / "symbols.noi").read_text())[1], 16)
addresses = {key.lower(): base + 2 * int(offset) for key, offset in
             re.findall(r"VAR_(\w+) = (\d+)", (debug / "globals.i").read_text())}
out = csv.writer(sys.stdout)
out.writerow(["trial", "display_frame", "tick", "hud_tick", "physics_advanced"])
for control in (False, True):
    p = PyBoy(rom, window="null", ram_file=io.BytesIO(bytes(32768)))
    p.set_emulation_speed(0)
    try:
        for frames, button in [(150, None), (6, "down"), (14, None), (8, "start"), (450, None)]:
            if button:
                p.button_press(button)
            p.tick(frames, True, False)
            if button:
                p.button_release(button)
        assert p.memory[addresses["phase"]] == 2
        p.button_press("right")
        for _ in range(121):
            if control:
                # Suppress periodic panel refresh, preserving normal state-change checks.
                p.memory[addresses["hud_tick"]] = 1
            before = p.memory[addresses["tick"]]
            p.tick(1, True, False)
            after = p.memory[addresses["tick"]]
            out.writerow(["suppress_refresh" if control else "stock", p.frame_count,
                          after, p.memory[addresses["hud_tick"]], int(before != after)])
    finally:
        p.stop(False)
