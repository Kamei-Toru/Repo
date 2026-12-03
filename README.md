# Repo — Version 2.1a

Prepare GitHub repositories, open their remote pages, and enter the first local
project from zsh. The zsh, Perl, and Python workflows share a validated
configuration manager and a terminal helper.

```zsh
repo my-project
repo frontend backend
rf
```

## Check repository changes with gchk 2.1a

`gchk.py` uses Python 3.9 or later and Git. Online comparisons require a Git
version supporting `git fetch --porcelain` and access to github.com through
HTTPS or SSH. Python packages and the GitHub CLI are unnecessary for gchk.

```zsh
gchk --version
gchk
gchk --local-only ~/Projects/Repo
gchk --offline ~/Projects/Repo
gchk --remote origin --branch main ~/Projects/Repo
```

The same shell integration that defines `rf` defines `gchk`. Open a new
Terminal session or reload it with `source ~/.zshrc` after deployment.
You can also run `python3 ~/Projects/Repo/gchk.py` directly. Supply working-tree roots
as separate arguments. Quote paths containing spaces and use `--` before
positional paths beginning with a dash. With no paths, gchk reads
`PROJECTS_DIR` from the adjacent physical `rep.conf` without executing it.
The fallback order is `R_PROJECTS` and then `~/Projects`. If the configured
root yields no targets, or every explicit path is invalid, gchk searches
`~/Projects`. Discovery includes nested working trees and initialized
submodules, skips symbolic links, and deduplicates working-tree roots.

The default mode checks local changes and compares the local HEAD with the
GitHub branch named by the current branch's upstream. Explicit `--remote`
and `--branch` override the upstream for every target. Detached HEAD requires
an explicit comparison target. A repository with no local commit can still
be checked for uncommitted changes.

Online mode fetches only the comparison branch. Its remote-tracking
reference and Git objects can change. The working tree, staging area, local
branches, and GitHub remain unchanged. An acquisition record under the Git
common directory stores the endpoint fingerprint, branch, commit and
acquisition time. Offline mode accepts a matching record acquired within
one calendar year, including both endpoints, using the Mac's local timezone.
An existing reference becomes eligible after a successful gchk fetch.
`--local-only` and `--offline` disable Git transport. A failed online fetch
is reported as an unavailable comparison.

Results distinguish uncommitted changes from GitHub differences. A GitHub
difference compares the two commit snapshots directly, from GitHub to local
HEAD, including when their histories diverge. Quoted fields preserve
distinctions between unusual paths, and rename records include both paths.

### Short mode options

| Short option | Long option |
| --- | --- |
| `-lo` | `--local-only` |
| `-off` | `--offline` |
| `-up` | `--unpushed` |
| `-um` | `--unmerged-main` |

For example, run `gchk -lo ~/Projects/Repo` to check local changes.

### Check all branches

```zsh
gchk --unpushed ~/Projects/Repo
gchk --unmerged-main ~/Projects/Repo
gchk --unmerged-main --remote origin ~/Projects/Repo
```

- `--unpushed` compares each local branch, including main, with the freshly
  fetched tip of its configured GitHub upstream. It reports net file changes
  from the merge base to the local tip and reports any uncommitted changes in
  the current working tree separately. A missing upstream is reported as an
  incomplete check. Use `--remote` to restrict the check to branches tracking
  that remote.
- `--unmerged-main` compares local branches with local main and GitHub
  branches with main on the same remote. It reports changes introduced on
  each branch whose resulting file entries still differ from main.
  Identical entries are omitted even after a squash or cherry-pick.
  Files with differing changes on both sides are marked `needs review`.
  The mode checks committed trees only. Use `--remote` to select the GitHub
  remote while retaining the local check.

The two modes are mutually exclusive and do not switch branches or push.
They fetch current GitHub branch heads and update their remote-tracking
refs. Deleted remote branches are omitted from comparisons. Existing
offline acquisition records are not refreshed by these modes. Missing
main branches, failed fetches, and histories without a unique merge base
are reported without stopping other branch checks.

| Exit code | Meaning |
| --- | --- |
| 0 | At least one target and all requested checks completed |
| 1 | At least one check completed and at least one error occurred |
| 2 | An error occurred and no check completed |
| 3 | Discovery completed without errors and found no targets |

For a checkout already at `~/Projects/Repo`, run the release's
`deploy_gchk.zsh` next to the supplied update files. It updates the scripts and
documentation to version 2.1a without creating persistent backups, and adds the gchk link
when `~/Repo` is an existing separate link directory. Use `--check` to
preview deployment. The regular installer still manages fresh setups and
retains its existing backup behavior.

## Installation

Repo scripts and shell commands report version 2.1a. Version options do not
read configuration, create directories, or contact GitHub. For example:

```zsh
zsh ~/Repo/repo_conf.zsh --version
zsh ~/Repo/repo_install.zsh --version
zsh ~/Repo/repo_shell.zsh --version
zsh ~/Repo/repo_term.zsh --version
python3 ~/Repo/repo.py --version
```

Requirements: zsh (including its standard `zsh/system` module), Git, GitHub CLI,
iconv, and the runtime you use (Perl or Python 3). macOS includes iconv.
The installer requires Python 3. Fuzzy navigation uses fzf and, by default, ghq.

On macOS with Homebrew:

```zsh
brew install git gh ghq fzf python perl
gh auth login --hostname github.com
gh auth setup-git --hostname github.com
```

Configure your Git name and email if needed. Extract the update **outside** the
existing repository, then run from the extracted `Repo` directory:

```zsh
zsh repo_install.zsh
source ~/.zshrc
repo --version
```

Expected shell version: `repo 2.1a`.

The installer updates named files individually in `~/Projects/Repo` and creates
matching links in `~/Repo`. It keeps `.git`, unrelated files, and existing
`rep.conf` values. Both a `~/Repo` directory link and individual file links are
supported. Previous changed project files are backed up under `~/.repo-backups`.
The installer validates saved configuration before replacing any files. Each
file is replaced atomically. On handled errors or interrupts, installer-owned
writes are restored if no other process has changed them. A newly created,
valid configuration is retained. Backups remain available for inspection.
Before changing `~/Projects/Dotfiles/.zshrc`, the installer saves its physical
contents as `~/.zshrc.YYYYMMDD`, then `~/.zshrc.YYYYMMDD.1`, `.2`, and so on.
Numbering starts at 1, existing files are never overwritten, and an unchanged
startup file does not create another backup. The home-directory `.zshrc` link
is retained when it identifies the specified physical file.

The startup arrangement is:

- `~/.zshrc` links to `~/Projects/Dotfiles/.zshrc`.
- That file sets `R_HOME="$HOME/Repo"` and sources `~/Repo/repo_shell.zsh`.
- Runtime scripts and configuration are accessed through `~/Repo` links.

## Commands

| Command | Action |
| --- | --- |
| `repo [NAME ...]` | Prepare repositories and enter the first local project |
| `rz`, `rp`, `ry` | Select zsh, Perl, or Python for that invocation |
| `rf` | Choose a local repository with fuzzy search |
| `conf [settings]` | Create or update configuration |
| `repo -h`, `conf -h` | Display concise English help |
| `repo --version` | Display the shell integration version |

Direct runtime commands also work: `zsh ~/Repo/repo.zsh NAME`,
`perl ~/Repo/repo.pl NAME`, and `python3 ~/Repo/repo.py NAME`. Only the zsh shell
functions can change the calling shell's directory.

## Configuration

The physical file is `~/Projects/Repo/rep.conf`. All runtimes use the
`~/Repo/rep.conf` link through the validating `~/Repo/repo_conf.zsh` manager. The
manager creates a missing configuration and project directory automatically.
A missing physical config is recreated from defaults before `repo` or `rf`
continues. An invalid config is reported; it is never silently reset.

```zsh
conf
conf --dir "$HOME/Work projects" --visibility private
conf ENGINE=python OPEN_WEB=false --show
conf --show
conf --check
conf --reset
```

Without settings, `conf` creates defaults when missing and retains saved
values when present. Unspecified keys use saved values or their defaults.
`--reset` explicitly starts from defaults. Concurrent reads and updates use an
OS-managed advisory lock, avoiding lost settings during simultaneous updates.
Lock metadata lives under `~/.repo-locks`; OS locks are released when the
process exits. Existing settings are preserved by
installation. The supplied `rep.conf` is a default example; it is not copied
over a customized configuration.

### Format

Use UTF-8 text with one literal `KEY=VALUE` per line. Blank lines and lines
starting with `#` are allowed. Do not surround values with shell quotes. Spaces
and `=` inside values are retained. Only a leading `~` or `~/` in `PROJECTS_DIR`
is expanded; shell variables, substitutions, and commands are not evaluated.
Unknown keys, duplicate file keys, invalid UTF-8, invalid values, and control
characters are rejected. `--check` validates without creating files or
directories. Conflicting output modes are rejected.

```text
PROJECTS_DIR=~/Projects
VISIBILITY=private
ENGINE=zsh
OPEN_WEB=true
RETURN_TERMINAL=true
FOCUS_DEBUG=false
SYNC_EXISTING=true
IMPORT_EXISTING=true
USE_GHQ=true
COMMIT_MESSAGE=Import existing files
DEFAULT_BRANCH=main
```

| Setting | Default | Meaning |
| --- | --- | --- |
| `PROJECTS_DIR` | `~/Projects` | Root for new local repositories; created if missing |
| `VISIBILITY` | `private` | `private` or `public` for newly created remotes |
| `ENGINE` | `zsh` | Default `repo` runtime: `zsh`, `perl`, or `python` |
| `OPEN_WEB` | `true` | Open prepared or selected repositories in the browser |
| `RETURN_TERMINAL` | `true` | Return to the terminal after browser opening on macOS |
| `FOCUS_DEBUG` | `false` | Print successful terminal-restoration diagnostics |
| `SYNC_EXISTING` | `true` | Fetch and fast-forward existing local repositories |
| `IMPORT_EXISTING` | `true` | Add, commit, and push local files when creating a remote |
| `USE_GHQ` | `true` | Include ghq repositories in discovery and fuzzy navigation |
| `COMMIT_MESSAGE` | `Import existing files` | Commit message for a new remote's local import |
| `DEFAULT_BRANCH` | `main` | Initial branch when initializing a plain local directory |

`VISIBILITY` never changes existing GitHub repositories. `DEFAULT_BRANCH` does
not rename existing local or GitHub branches. With `IMPORT_EXISTING=false`,
files are retained and linked without an automatic commit or push. With
`SYNC_EXISTING=false`, existing local content is left in place without fetching
or merging. Changing `PROJECTS_DIR` does not move existing repositories.

Legacy environment overrides `R_PROJECTS`, `R_ENGINE`, and `R_FOCUS_DEBUG`
remain available. They take precedence for that invocation. When creating a
new config, their current values seed the corresponding defaults. For example:

```zsh
R_ENGINE=perl repo my-project
R_FOCUS_DEBUG=1 repo my-project
```

## Repository behavior

Names refer to repositories owned by the authenticated GitHub.com user, not
URLs or `owner/name`. Missing or invalid names prompt for input. New remotes
are private by default. Existing linked checkouts under the configured root,
the current directory, or ghq are reused; missing checkouts are cloned.

Existing repositories synchronize by fast-forward only. A changed worktree is
detected before fetch, so it can still be entered when network access is
unavailable. All configured fetch URLs and explicit push URLs must identify
the intended GitHub repository; a mismatch is rejected before creating a remote
or importing files. Uncommitted changes
stop synchronization and remain untouched, while the shell still enters the
first validated local repository. Conflicting remotes and nonempty unlinked
directories require manual reconciliation. Existing remotes are not replaced,
and pushes are not forced. Successful earlier operations are not rolled back
if a later repository fails. A nonzero exit status reports a failure or skipped
synchronization even if directory switching succeeds.

Prepare `.gitignore` before importing existing files. The default import uses
`git add --all`, so every nonignored file and deletion is staged.

`rf` reads the same configuration, enters the selected directory, and opens its
remote if `OPEN_WEB=true`. Successful terminal restoration is quiet unless
`FOCUS_DEBUG=true`. Unverified window visibility remains a warning, and real
activation-verification failures remain visible. Cross-desktop behavior still
depends on macOS Mission Control, Automation, and Accessibility settings.

## Verification

```zsh
python3 test_repo_config.py
zsh -n repo_conf.zsh
zsh -n repo_term.zsh
zsh -n repo_shell.zsh
zsh -n repo.zsh
perl -c repo.pl
python3 -m py_compile repo.py
```

`test_repo_local.py` invokes the same suite for compatibility.

Tests use real local Git repositories and mocked GitHub/browser/focus commands.
They do not create real GitHub repositories, publish files, or switch desktops.
Actual GUI focus behavior must be checked on the target Mac.

## Shared terminal helper and source review

`repo_term.zsh` contains the single terminal capture/restore implementation used by
all runtimes and shell functions. It is installed physically in
`~/Projects/Repo` and called through `~/Repo/repo_term.zsh`. Successful restoration
remains silent by default; `ACTIVE_ONLY` remains a visibility warning. Direct
runtime commands and shell functions return nonzero when activation
verification fails while retaining any available local destination.

See [REVIEW.md](REVIEW.md) for the review findings, fixes, and regression tests.

## Version 1.8a migration

The helper files are now `repo_install.zsh`, `repo_shell.zsh`, and
`repo_term.zsh`, avoiding collisions with helper names from other projects.
All runtime calls and new symbolic links use these names. Existing Repo source
lines that load `shell.zsh` are migrated to `repo_shell.zsh`; unrelated project
source lines and legacy physical files/links are not deleted.

The required physical zsh configuration is `~/Projects/Dotfiles/.zshrc` and the
startup link is `~/.zshrc`. On a case-insensitive filesystem, an existing link
spelled `dotfiles` is accepted if it identifies that same physical file. A link
to an unrelated configuration is rejected rather than silently redirected.

## Version 1.8a filename update

The configuration manager is now `repo_conf.zsh`. The test entry points are
`test_repo_config.py` and `test_repo_local.py`. All callers, installation links,
module imports, version output, and examples use the new names. The `conf` shell
command and the `rep.conf` data filename are unchanged. Every script reports
version `1.8a` with `--version`. Existing configuration values are preserved.

## Version 1.8a argument handling

All nine scripts support `-v` and `--version` without side effects.
The `repo`, `rz`, `rp`, and `ry` commands skip repository arguments starting
with ASCII `-`, including `--`; help and version options take precedence.
If all repository arguments are skipped, the command exits successfully without
prompting, loading settings, opening a browser, or changing directories.
With no arguments, repository commands still prompt for a name. For example,
`repo --ignored alpha -skip beta` prepares alpha and beta and enters alpha.

Use `conf --visibility public` or `conf --visibility private` to set visibility.
The former visibility shortcut `conf -v MODE` is replaced by the version option.
`rf -v` displays its version; other arguments to `rf` skip repository selection.
Configuration, installer, and terminal-helper options retain their validation;
configuration values such as `--dir PATH` continue to be parsed normally.
