# git-forkmap

A single-file Python script that draws how your branches fork from `main`, as a [Graphviz](https://graphviz.org/) diagram, including branches stacked on top of other branches.

![Branches forking from main](docs/example.svg)

*A sample repository: `main` in the blue column, a stacked pair of feature branches on the right, a branch that's been merged back, and a label on each branch tip saying how far behind `main` it is (green when it's up to date, amber when it's behind).*

## Why

`git log --graph` shows everything, and with a handful of feature branches, some of them built on each other, the picture gets hard to read in a terminal. I wanted a clean diagram that answers the questions I actually have before rebasing or opening pull requests: where does each branch leave `main`, which branches are stacked on which, and which ones have fallen behind.

## What it does

- **Finds where each branch forks.** It computes the merge base of every branch with the base branch, then draws only the commits from the oldest fork point up to each branch tip. Older history is left out.
- **Draws real history.** Every commit links to its drawn parents, so stacked branches and merges appear the way git sees them, not as a simplified tree.
- **Keeps `main` straight.** Commits on the base branch are grouped in their own column so the trunk stays easy to follow.
- **Shows how far behind each branch is.** Each branch tip gets a label with its name and the number of commits it is behind the base.
- **Picks branches by pattern.** Draw every local branch, or only the ones matching names or `for-each-ref` patterns such as `feat/` or `todo*`.
- **Any output format.** Without `-o` it prints the DOT source; with `-o` it renders to whatever format the extension names (`.svg`, `.png`, `.pdf`, ...).

## Install

Requires [uv](https://docs.astral.sh/uv/) and Graphviz (the `dot` program) for rendering images. The script declares its own dependencies with [inline script metadata (PEP 723)](https://peps.python.org/pep-0723/), so uv installs GitPython and graphviz into a cached environment on first run. There's nothing else to set up.

```sh
curl -O https://raw.githubusercontent.com/emilywilder/git-forkmap/main/git-forkmap.py
chmod +x git-forkmap.py        # optional: its shebang runs it with `uv run --script`
```

## Usage

Run it from inside any git repository:

```text
uv run git-forkmap.py [-b BASE] [-t TITLE] [-o OUTPUT] [branch-or-pattern ...]
```

| Option | Meaning |
| --- | --- |
| `branch-or-pattern` | Local branches or `for-each-ref` patterns to draw. Default: every local branch. |
| `-b`, `--base` | The branch the others fork from. Default: `main`, then `master`. |
| `-t`, `--title` | A title for the graph. |
| `-o`, `--output` | Render to this file, in the format its extension names, instead of printing DOT source. |

Examples:

```sh
# Every local branch against main, as an SVG
uv run git-forkmap.py -o branches.svg

# Only feature branches, against develop
uv run git-forkmap.py -b develop -o features.png 'feat/'

# DOT source to stdout, for further editing
uv run git-forkmap.py > branches.dot
```

Branches that share no history with the base are skipped with a warning.

### As a git subcommand

Put the script on your `PATH` as `git-forkmap` and git picks it up as a subcommand:

```sh
chmod +x git-forkmap.py
ln -s "$PWD/git-forkmap.py" ~/.local/bin/git-forkmap
git forkmap -o branches.svg
```

## Built with

- Python 3.11, run as a self-contained [uv script](https://docs.astral.sh/uv/guides/scripts/)
- [GitPython](https://gitpython.readthedocs.io/) for merge bases and commit walks
- [graphviz](https://graphviz.readthedocs.io/) for building and rendering the graph

## License

[MIT](LICENSE)
