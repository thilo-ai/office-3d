"""Job for the open Blender window: the two signs are put on the wall, seen from the front and from the side."""
import sys

ROOT = "ROOT_OF_THE_REPOSITORY"
sys.dont_write_bytecode = True
sys.path[:] = [ROOT] + [p for p in sys.path if p != ROOT]
for name in [n for n in sys.modules if n == "office" or n.startswith("office.")]:
    del sys.modules[name]
from office import show                                                        # noqa: E402


def steps():
    yield from show.build_signs()
    yield 0.8
