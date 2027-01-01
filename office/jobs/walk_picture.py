"""Job for the open Blender window: the measured big picture of the walk, for four minutes."""
import os
import sys

ROOT = "ROOT_OF_THE_REPOSITORY"
sys.dont_write_bytecode = True
sys.path[:] = [ROOT] + [p for p in sys.path if p != ROOT]
for name in [n for n in sys.modules if n == "office" or n.startswith("office.")]:
    del sys.modules[name]
from office import show                                                        # noqa: E402


def steps():
    yield from show.show_picture(os.path.expanduser("~/work/demo/office-3d-walk/test/00330.png"), 240)
