#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["GitPython>=3.1.40", "graphviz>=0.20"]
# ///
"""Draw how branches fork from a base branch, as a Graphviz graph.

Branches are local branch names or for-each-ref patterns ('todo*', 'feat/'); with none, every
local branch is drawn. The base defaults to main, then master. The graph starts at the oldest
point where a drawn branch leaves the base, and each commit links to its parents, so a branch
built on another branch, or one with merges, is drawn as git sees it.

    git_branch_graph.py [-b base] [-t title] [-o file] [branch-or-pattern ...] > branches.dot
"""

import argparse
import sys
import textwrap
from pathlib import Path

import git
import graphviz

BASE_COLOUR = "#7a9cc6"
CURRENT_COLOUR = "#4a8f4a"
BEHIND_COLOUR = "#c69a3a"


def die(message: str) -> None:
    sys.exit(f"{Path(sys.argv[0]).name}: {message}")


def label(commit: git.Commit) -> str:
    subject = textwrap.shorten(commit.summary, width=48, placeholder="...")
    return rf"{commit.hexsha[:7]}\n{graphviz.escape(subject)}"


def find_base(repo: git.Repo, wanted: str | None) -> str:
    names = {head.name for head in repo.heads}
    if wanted:
        try:
            repo.commit(wanted)
        except (git.BadName, ValueError):
            die(f"no such branch: {wanted}")
        return wanted
    for candidate in ("main", "master"):
        if candidate in names:
            return candidate
    die("no main or master branch; pass -b <base>")


def find_branches(repo: git.Repo, base: str, patterns: list[str]) -> list[str]:
    refs = [f"refs/heads/{pattern}" for pattern in patterns] or ["refs/heads"]
    found = repo.git.for_each_ref("--format=%(refname:short)", *refs).splitlines()
    return [name for name in dict.fromkeys(found) if name != base]


def build_graph(repo: git.Repo, base: str, branches: list[str], title: str | None) -> graphviz.Digraph:
    # Where each branch leaves the base; a branch with unrelated history is left out
    forks: dict[str, git.Commit] = {}
    for branch in branches:
        if merge_bases := repo.merge_base(base, branch):
            forks[branch] = merge_bases[0]
        else:
            print(f"{Path(sys.argv[0]).name}: skipping {branch}, which shares no history with {base}",
                  file=sys.stderr)
    if not forks:
        die(f"no branch shares history with {base}")
    drawn = list(forks)

    # The oldest fork point is the common ancestor of them all (GitPython wants two or more)
    fork_points = list(dict.fromkeys(forks.values()))
    boundary = repo.merge_base(*fork_points, octopus=True)[0] if len(fork_points) > 1 else fork_points[0]

    # Every commit to draw: from the boundary up to the base and to each branch
    commits = [boundary, *repo.iter_commits([base, *drawn, f"^{boundary}"], topo_order=True, reverse=True)]
    shown = {commit.hexsha for commit in commits}
    on_base = {boundary.hexsha} | {commit.hexsha for commit in repo.iter_commits(f"{boundary}..{base}")}

    graph = graphviz.Digraph(
        "git_branches",
        graph_attr={"rankdir": "TB", "newrank": "true"},
        node_attr={"shape": "box", "style": "rounded,filled", "fillcolor": "white",
                   "fontname": "sans-serif", "fontsize": "10"},
        edge_attr={"color": "#555555"},
    )
    if title:
        graph.attr(label=graphviz.escape(title), labelloc="t", fontname="sans-serif")

    with graph.subgraph(name="cluster_base") as cluster:
        cluster.attr(label=graphviz.escape(base), style="filled", fillcolor="#eef3fb", color=BASE_COLOUR)
        for commit in commits:
            if commit.hexsha in on_base:
                cluster.node(commit.hexsha, label(commit))

    for commit in commits:
        if commit.hexsha not in on_base:
            graph.node(commit.hexsha, label(commit))

    # Each commit to its parents that are drawn; the base's own line keeps the column straight
    for commit in commits:
        for parent in commit.parents:
            if parent.hexsha not in shown:
                continue
            straight = commit.hexsha in on_base and parent.hexsha in on_base
            graph.edge(parent.hexsha, commit.hexsha, weight="10" if straight else None)

    # A label for each branch tip, with how far the branch is behind the base
    for n, branch in enumerate([base, *drawn], start=1):
        if branch == base:
            text, colour = graphviz.escape(branch), BASE_COLOUR
        else:
            behind = int(repo.git.rev_list("--count", f"{branch}..{base}"))
            text = rf"{graphviz.escape(branch)}\n{behind} behind {graphviz.escape(base)}"
            colour = BEHIND_COLOUR if behind else CURRENT_COLOUR
        graph.node(f"ref{n}", text, shape="cds", fillcolor=colour, fontcolor="white")
        graph.edge(repo.commit(branch).hexsha, f"ref{n}", style="dashed", arrowhead="none", color=colour)

    return graph


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("-b", "--base", help="the branch the others fork from (default: main, then master)")
    parser.add_argument("-t", "--title", help="a title for the graph")
    parser.add_argument("-o", "--output", type=Path,
                        help="render to this file with dot, in the format its extension names (.svg, .png, ...), "
                             "instead of printing the dot source")
    parser.add_argument("branches", nargs="*", metavar="branch-or-pattern",
                        help="local branches or for-each-ref patterns (default: every local branch)")
    args = parser.parse_args()

    try:
        repo = git.Repo(search_parent_directories=True)
    except (git.InvalidGitRepositoryError, git.NoSuchPathError):
        die("not in a git repository")

    base = find_base(repo, args.base)
    branches = find_branches(repo, base, args.branches)
    if not branches:
        die(f"no branches to draw besides {base}")

    graph = build_graph(repo, base, branches, args.title)
    if args.output:
        graph.render(outfile=args.output, cleanup=True)
    else:
        print(graph.source, end="")


if __name__ == "__main__":
    main()
