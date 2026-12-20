"""Draw how git branches fork from a base branch, as a Graphviz graph."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("git-forkmap")
except PackageNotFoundError:  # running from a source tree that isn't installed
    __version__ = "unknown"
