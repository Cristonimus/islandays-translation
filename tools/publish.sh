#!/usr/bin/env bash
# Publish the new translation:
#   1. keep the old (v1) translation on branch "legacy-v1", marked DEPRECATED
#   2. commit the new translation to "main" (never game files, emulator or toolbox sources)
#   3. push both, tag the version, and optionally mark old GitHub releases as deprecated
#
# usage:  bash tools/publish.sh --dry-run   # show what would happen, change nothing
#         bash tools/publish.sh             # do it (asks before every step that changes something)
#         bash tools/publish.sh -y          # do it without asking
set -euo pipefail

REMOTE=origin
MAIN=main
LEGACY=legacy-v1
MAX_FILE_KB=2048                      # refuse to commit any single file bigger than this

DRY=0; YES=0
for a in "$@"; do
  case "$a" in
    --dry-run|-n) DRY=1 ;;
    -y|--yes) YES=1 ;;
    *) echo "unknown option: $a"; exit 2 ;;
  esac
done

die()  { echo "error: $*" >&2; exit 1; }
step() { echo; echo "==> $*"; }
ask()  {   # ask "question" -> returns 0 for yes
  [ "$YES" = 1 ] && return 0
  read -r -p "$1 [y/N] " r; [[ "$r" =~ ^[Yy]$ ]]
}
run()  { if [ "$DRY" = 1 ]; then echo "   (dry run) $*"; else "$@"; fi; }

cd "$(git rev-parse --show-toplevel)"
[ -f translation/VERSION ] || die "translation/VERSION missing (run from the islandays-translation repo)"
VERSION="$(head -n1 translation/VERSION | tr -d '[:space:]')"
REPO_URL="$(git remote get-url "$REMOTE" | sed -E 's#^git@github.com:#https://github.com/#; s#\.git$##')"
TAG="$VERSION"
[ "$(git branch --show-current)" = "$MAIN" ] || die "check out '$MAIN' first"

# ------------------------------------------------------------------ 0. sanity checks
step "Checking the repository"
if [ "$DRY" = 1 ]; then
  echo "   (dry run) not fetching; using the last known $REMOTE/$MAIN"
else
  git fetch "$REMOTE"
fi
OLD="$(git rev-parse "$REMOTE/$MAIN")"
[ "$(git rev-parse HEAD)" = "$OLD" ] || \
  die "local $MAIN ($(git rev-parse --short HEAD)) is not the same commit as $REMOTE/$MAIN ($(git rev-parse --short "$OLD")). Pull or reconcile first."
echo "   old translation = $REMOTE/$MAIN at $(git rev-parse --short "$OLD"): $(git log -1 --format=%s "$OLD")"
echo "   new version     = $VERSION"

# ------------------------------------------------------------------ 1. legacy branch
step "1/4  Preserve the old translation on branch '$LEGACY' (marked deprecated)"
if git ls-remote --exit-code --heads "$REMOTE" "$LEGACY" >/dev/null 2>&1; then
  echo "   $REMOTE/$LEGACY already exists; skipping."
elif ask "Create '$LEGACY' from $(git rev-parse --short "$OLD") with a DEPRECATED notice and push it?"; then
  if [ "$DRY" = 1 ]; then
    echo "   (dry run) git worktree add -b $LEGACY <tmp> $OLD; add DEPRECATED notice; commit; push"
  else
    WT="$(mktemp -d)"
    if git show-ref --verify --quiet "refs/heads/$LEGACY"; then
      git worktree add "$WT" "$LEGACY"
    else
      git worktree add -b "$LEGACY" "$WT" "$OLD"
    fi
    NOTICE="> [!WARNING]
> **DEPRECATED.** This branch holds the old machine translation (v1) of Island Days and is kept only
> for reference. It is incomplete (untranslated daily choices, menus and graphics) and is no longer
> maintained. Use the new translation on the [\`$MAIN\`]($REPO_URL/tree/$MAIN) branch and the latest
> release instead."
    (
      cd "$WT"
      printf '%s\n' "# DEPRECATED" "" "$NOTICE" > DEPRECATED.md
      if [ -f README.md ]; then
        { printf '%s\n\n' "$NOTICE"; cat README.md; } > README.md.new && mv README.md.new README.md
      fi
      git add DEPRECATED.md README.md
      git commit -q -m "Mark the v1 translation as deprecated

The complete retranslation now lives on $MAIN."
    )
    git push -u "$REMOTE" "$LEGACY"
    git worktree remove "$WT"
  fi
else
  echo "   skipped."
fi

# ------------------------------------------------------------------ 2. stage the new translation
step "2/4  Stage the new translation on '$MAIN'"
if git ls-files --error-unmatch translated_files >/dev/null 2>&1; then
  echo "   removing the old translation's game files (translated_files/) from $MAIN (they stay on $LEGACY)"
  run git rm -r -q --cached translated_files
fi
if [ "$DRY" = 1 ]; then
  STAGED="$( { git diff --cached --name-only; git add -A -n . | sed -E "s/^add '(.*)'$/\1/"; } | sort -u)"
else
  git add -A
  STAGED="$(git diff --cached --name-only --diff-filter=ACMR)"
fi

# safety net: never commit game data, dumps, emulator/toolbox sources or big binaries
BAD="$(printf '%s\n' "$STAGED" | grep -Eia \
  '(^|/)(game|work|build|dist|romfs|exefs)/|\.(cci|cia|3ds|cxi|app|nds|zip|7z|rar|arc|bclim|bcfnt|bclyt|bcmdl|bcsar|awb|acb|usm|ips|ctm|elf)$|switch-toolbox|azahar|citra' \
  | grep -v '^tools/legacy/' || true)"
[ -z "$BAD" ] || die "refusing to commit these files (game data / third-party sources):
$BAD
Add them to .gitignore or unstage them (git reset HEAD -- <file>) and run again."
BIG=""
while IFS= read -r f; do
  [ -f "$f" ] || continue
  kb=$(( $(wc -c < "$f") / 1024 ))
  [ "$kb" -le "$MAX_FILE_KB" ] || BIG+="$f (${kb} KB)"$'\n'
done <<< "$STAGED"
[ -z "$BIG" ] || die "refusing to commit files larger than ${MAX_FILE_KB} KB:
$BIG"

echo "   $(printf '%s\n' "$STAGED" | grep -c . || true) files to commit:"
printf '%s\n' "$STAGED" | sed -E 's#^(translation/script/[^/]+)/.*#\1/...#' | sort | uniq -c | sed 's/^/     /'

# ------------------------------------------------------------------ 3. commit + push main
step "3/4  Commit and push '$MAIN'"
MSG="Island Days retranslation $VERSION

Complete new English translation, replacing the old machine translation (now on $LEGACY):
- every script line retranslated with context (all routes, endings, battles, mornings)
- daily activity choices, menus, save/load prompts, gallery, ending list, credits and
  battle text translated in the executable (translation/code_strings.tsv)
- all image-based text redrawn, including the 17 tutorial screens
- engine fixes: proportional English font, automatic pagination, longer name/choice
  buffers, backlog name overflow, enlarged text boxes, v1.1 update support
- translation version shown on the title screen
- docs/TRANSLATING.md: guide for translating the game into other languages

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
if ask "Commit these files to $MAIN and push to $REMOTE?"; then
  if [ "$DRY" = 1 ]; then
    echo "   (dry run) git commit -m \"Island Days retranslation $VERSION ...\""
    echo "   (dry run) git push $REMOTE $MAIN"
  else
    git commit -q -m "$MSG"
    git push "$REMOTE" "$MAIN"
  fi
else
  echo "   not committed. Changes are left staged."
  exit 0
fi

# ------------------------------------------------------------------ 4. tag + GitHub releases
step "4/4  Tag $TAG and update GitHub releases"
if git rev-parse -q --verify "refs/tags/$TAG" >/dev/null; then
  echo "   tag $TAG already exists; skipping."
elif ask "Create tag $TAG and push it?"; then
  run git tag -a "$TAG" -m "Island Days English translation $VERSION"
  run git push "$REMOTE" "$TAG"
fi

if ! command -v gh >/dev/null 2>&1; then
  echo "   GitHub CLI (gh) not found. To finish by hand on GitHub:"
  echo "     - edit each old release: tick 'pre-release' and put [DEPRECATED] in the title"
  echo "     - create a release for $TAG and attach the zips from dist/ (python3 tools/package.py)"
  exit 0
fi

OLD_TAGS="$(gh release list --limit 100 --json tagName -q '.[].tagName' | grep -vx "$TAG" || true)"
if [ -n "$OLD_TAGS" ] && ask "Mark these old releases as deprecated (pre-release + [DEPRECATED] title): $(echo $OLD_TAGS)?"; then
  for t in $OLD_TAGS; do
    name="$(gh release view "$t" --json name -q .name)"
    case "$name" in "[DEPRECATED]"*) continue ;; esac
    body="$(gh release view "$t" --json body -q .body)"
    notes="> **DEPRECATED:** this is the old machine translation. Download the [latest release]($REPO_URL/releases/latest) instead.

$body"
    run gh release edit "$t" --prerelease --title "[DEPRECATED] ${name:-$t}" --notes "$notes"
  done
fi

if [ -d dist/luma ] && [ -d dist/azahar ] && ask "Create a DRAFT GitHub release $TAG with the dist/ zips (you publish it after checking)?"; then
  ZIPS="$(mktemp -d)"
  if [ "$DRY" = 0 ]; then
    command -v zip >/dev/null || die "'zip' is not installed"
    (cd dist/luma && zip -qr "$ZIPS/IslandDays-EN-$VERSION-3DS-Luma.zip" luma)
    (cd dist/azahar && zip -qr "$ZIPS/IslandDays-EN-$VERSION-Azahar.zip" load)
  fi
  run gh release create "$TAG" --draft --latest --title "Island Days English Translation $VERSION" \
    --notes "Complete retranslation. Requires the v1.1 update. See the README for installation." \
    "$ZIPS"/*.zip
fi

step "Done."
