#!/bin/sh
# loopkit installer: adds the marketplace and installs the plugin for one project.
#
# Usage:  sh install.sh [project-folder]
#         LOOPKIT_SOURCE=<owner/repo | git URL | local path> sh install.sh [project-folder]
#
# Safe to run again. It changes nothing in your project except Claude Code's
# plugin entry for it; the project files are written later by /loopkit:start.
set -eu

SOURCE="${LOOPKIT_SOURCE:-OWNER/loopkit}"
DIR="${1:-.}"

# Run from a clone of the kit: take the source from the clone's own origin (owner/repo on GitHub).
HERE="$(cd "$(dirname "$0")" 2>/dev/null && pwd || true)"
case "$SOURCE" in
  OWNER/*)
    if [ -n "$HERE" ] && [ -f "$HERE/.claude-plugin/marketplace.json" ]; then
      ORIGIN="$(git -C "$HERE" remote get-url origin 2>/dev/null || true)"
      case "$ORIGIN" in
        *github.com[:/]*) SOURCE="$(printf '%s' "$ORIGIN" | sed -e 's#^.*github\.com[:/]##' -e 's#\.git$##')" ;;
        *) SOURCE="$HERE" ;;
      esac
    fi ;;
esac

say() { printf '%s\n' "$*"; }
fail() { say "loopkit install: $*" >&2; exit 1; }

command -v claude >/dev/null 2>&1 || fail "the 'claude' command was not found. Install Claude Code first."
[ -d "$DIR" ] || mkdir -p "$DIR" || fail "cannot create $DIR"
cd "$DIR"

case "$SOURCE" in
  OWNER/*) fail "set LOOPKIT_SOURCE to the repository that holds loopkit (owner/repo), or to a local checkout." ;;
esac

say "1/3 adding the marketplace ($SOURCE)"
if ! claude plugin marketplace add "$SOURCE" >/dev/null 2>&1; then
  # Already added is fine; anything else shows up at the install step below.
  say "    marketplace not added now (it may already be known)"
fi

say "2/3 installing the plugin for this project"
claude plugin install loopkit@loopkit --scope project || fail "plugin install failed. For a private repository run 'gh auth login' and 'gh auth setup-git' first, then run this again."

say "3/3 done"
say ""
say "Next:"
say "  1. Open Claude Code in $(pwd)"
say "  2. Type:  /loopkit:go \"<your idea in one sentence>\""
say ""
say "Updates: switch auto-update on once per machine in /plugin > Marketplaces > loopkit."
say "Until then, update by hand with:  claude plugin update loopkit@loopkit"
