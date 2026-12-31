"""Job for the open Blender window: bar table, stool, plants, fridge and kitchen, one after another."""
import sys

ROOT = "ROOT_OF_THE_REPOSITORY"
sys.dont_write_bytecode = True
sys.path[:] = [ROOT] + [p for p in sys.path if p != ROOT]
for name in [n for n in sys.modules if n == "office" or n.startswith("office.")]:
    del sys.modules[name]
from office import catalogue                                                    # noqa: E402


def steps():
    yield from catalogue.alone(catalogue.REST)
    yield 0.8
