"""Job for the open Blender window: the glass wall is put together, then its door opens and closes."""
import sys

ROOT = "ROOT_OF_THE_REPOSITORY"
sys.dont_write_bytecode = True
sys.path[:] = [ROOT] + [p for p in sys.path if p != ROOT]
for name in [n for n in sys.modules if n == "office" or n.startswith("office.")]:
    del sys.modules[name]
from office import show                                                        # noqa: E402


def steps():
    yield from show.build_glass_wall()
    yield 0.8
