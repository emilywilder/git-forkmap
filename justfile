default:
    @just --list

# Install git-forkmap on your PATH (also usable as `git forkmap`)
install:
    uv tool install --reinstall .

# Remove the installed tool
uninstall:
    uv tool uninstall git-forkmap
