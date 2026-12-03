# Release 2.1a

Added exact gchk aliases -lo, -off, -up and -um. Arguments after -- remain
positional, and mode conflicts still return a usage error. Aligned all ten
installed script versions and the deployment helper with 2.1a.

Verified the version output, all 36 regression tests, and equivalent short
and long option results using local Git fixtures. Deployment preflight
passed. The installed checkout was not modified.

---

# Release 2.1

All ten installed scripts and the deployment helper report version 2.1.
This release includes the unpushed and main-integration comparison modes.
All 36 regression tests and the local branch-mode fixture passed.
Deployment preflight passed. The live checkout was not modified.

---

# Branch comparison modes

- Added separate unpushed and main-integration checks without checking out
  other branches. Remote heads are taken from the current fetch rather than
  stale remote-tracking refs. Main integration excludes identical file entries
  and calls out different changes on both sides as needing review.
- All 36 existing tests passed. Temporary Git repositories covered both new
  modes, local/remote divergence, a matching file independently changed on
  main, edits on both sides, missing upstreams, mode conflicts, and the
  original default, local-only, and offline modes.
- Deployment preflight passed. Live GitHub access and direct deployment to
  the actual checkout were not tested in this session.

---

# Shell integration and version alignment: 2.0

## Findings and applied fixes

- The interactive shell defined rf but had no gchk command. The same
  repo_shell.zsh file now defines gchk and forwards every argument and the
  Python exit status. The command leaves the caller's working directory intact.
- Existing scripts reported different component versions. All installed
  scripts and the related assertions now report or expect version 2.0.
  The configuration file is preserved by the deployment script.
- The update script now deploys the complete script set as well as README.md
  and REVIEW.md. It continues to avoid persistent backups.

## Verification

All 36 configuration, installation and shell regression tests passed.
A temporary checkout with a separate public link directory was deployed
twice. An interactive zsh session successfully ran gchk --version,
rf --version and repo --version. Every installed script reported 2.0.
The shell test covered a path containing a space and starting with a dash,
exit status propagation, and an unchanged working directory.

The actual checkout passed deployment preflight. Direct deployment to that
checkout and live GitHub authentication were not performed in this session.

---

# Source review: gchk 2.0

## Findings and applied fixes

| Priority | Finding | Applied fix |
| --- | --- | --- |
| High | The existing configuration helper can write settings and create directories even when asked for values. | Read only the literal PROJECTS_DIR setting from the checkout's rep.conf and fall back to R_PROJECTS or ~/Projects. |
| High | A branch reference alone does not establish when or where its data was acquired. | Store an atomic acquisition record containing the endpoint fingerprint, branch, timestamp and commit. Validate it against the current remote and reference before an offline comparison. |
| High | Fetch can change additional refs or the FETCH_HEAD file. A subsequent ref lookup can also see a different fetch. | Fetch only the named branch with an explicit ref mapping and use Git's porcelain fetch result as the snapshot. Disable tags, pruning, submodule recursion, maintenance, commit-graph writes and FETCH_HEAD writes. Request verbose porcelain output so up-to-date refs also produce an object ID. |
| High | Git commands may acquire optional locks or lazily fetch missing objects. | Disable optional locks and lazy fetch. Block Git transport during local discovery, status, diff and offline comparison. |
| Medium | Whitespace and rename records can be misinterpreted by line-oriented parsing. | Read NUL-delimited status/diff records as bytes and quote the displayed fields. |
| Medium | A standard installation and an update of an existing checkout have different side effects. | Add gchk.py to the regular installer file list. Provide a separate no-persistent-backup deployment command for existing checkouts, with preflight and in-process rollback for handled errors. |
| Medium | The version check expected repo_term.zsh 1.8a even though the checkout already contained 1.8b. | Make the version assertions component-specific and cover gchk.py 2.0. Preserve the public version of the original installer and existing runtime commands. |

## Impact on existing usage

The repo, rz, rp, ry and rf commands retain their invocation and behavior.
The existing installer now includes gchk.py in its explicit file set and
retains its existing backup and shell setup behavior. The release deployment
script updates the five release files and, when applicable, adds one public
gchk.py link. It leaves rep.conf, shell startup files, Git history and unrelated
project files intact during deployment. Normal gchk runs can update the selected
remote-tracking ref, Git objects and the acquisition record. gchk uses Git's
snapshot comparison irrespective of commit ancestry.

## Verification completed

- All 35 tests in test_repo_config.py passed in an isolated copy, including the
  version checks and existing Repo installation and invocation tests.
- Python compilation and zsh syntax checks passed. Deployment preflight passed
  against the existing checkout. Local-only mode read that checkout successfully.
- Temporary Git fixtures exercised local changes with a newline and space in
  the path, staged rename with an unstaged edit, invalid option combinations,
  arguments after --, and fallback discovery after invalid explicit paths.
- A local transport fixture exercised fresh fetch, up-to-date fetch, snapshot
  rename reporting, offline cache reuse, missing cache and changed reference
  rejection. The transport was substituted in the fixture only.
- Calendar boundary checks covered an ordinary year and February 29. Deployment
  was exercised twice in a temporary home, including creation of the public link
  and absence of persistent backup files. The existing checkout remained clean.

## Verification not performed

- Live HTTPS or SSH authentication and fetch against github.com.
- Actual deployment to the existing checkout, push, commit or GitHub merge.
- Every discovery permutation under macOS permissions, every submodule and
  partial-clone configuration, simultaneous external operations on the same ref,
  and DST transitions in all macOS time zones.

---

# Source review: 1.8a

The review examined configuration parsing and updates, installation, Git URL
validation, directory navigation on failure, and consistency across the three
runtime implementations. Changes retain the established defaults and command
names. Comments, help, messages, and documentation remain in English.

## Findings and fixes

| Priority | Finding | Change | Regression coverage |
| --- | --- | --- | --- |
| High | A saved-config error was detected after project files had already been replaced | Read-only `conf --check` preflight before installation writes | Invalid config leaves installed files and links untouched |
| High | A matching fetch URL could hide a different push URL or another configured fetch URL | Validate all fetch and explicit push URLs before remote creation/import; do not print raw URL credentials in these diagnostics | All runtimes reject conflicting and empty URL settings without creating a remote or committing files |
| Medium | Two concurrent config writers could overwrite each other's changes | Stable advisory lock plus atomic replacement; no stale lock-directory ownership scheme | Four simultaneous changes are all retained |
| Medium | Mid-install failure could leave mixed file versions | Atomic per-file writes, previous-file backups, and rollback for handled failures and interrupts | Provisioning failure and termination restore original files and preserve `.git`; invalid startup text is rejected early and concurrent startup edits are retained |
| Medium | Fetch failure could prevent navigation to an already known dirty worktree | Detect local changes before fetching | A deliberately failing fetch command is never called for dirty worktrees; every runtime returns the local path |
| Medium | Terminal code was duplicated across four files and direct runtimes handled failure differently | One `repo_term.zsh` helper, shared result policy, and consistent nonzero focus-failure status | Quiet success, debug output, visibility warnings, failed activation, and available directory output |
| Low | Unknown installer options were ignored; conflicting config modes and malformed text were not fully rejected | Reject unknown options, conflicting modes, invalid UTF-8, control characters, and physical-config symlinks | Rejected inputs preserve configuration and cause no GitHub calls |

## Verification

The suite contains 31 isolated tests with additional per-runtime subtests. It
uses real local Git repositories and mocked GitHub, browser, and activation
commands. It checks defaults, directory creation, private/public remotes,
literal values, config recovery, both link layouts, startup-backup numbering,
concurrency, installer preflight/rollback, remote safety, dirty navigation, and
terminal results. It does not publish to GitHub or manipulate the desktop.

Run `python3 test_repo_config.py` from this directory. `test_repo_local.py` is a compatible
entry point for the same suite. zsh, Perl, and Python syntax checks also apply.

Actual focus switching across macOS Spaces remains a target-machine check.
The helper distinguishes activation from window visibility and does not claim
that application activation alone proves a visible desktop switch. Rollback
preserves externally modified files and reports them instead of overwriting
concurrent changes. Newly created valid configuration data is retained.

## Version 1.8a follow-up review

- All nine executable scripts have an English `Version: 1.8a` comment and a
  side-effect-free `--version` path; the sourced shell file does not exit its
  caller when the caller supplies that argument.
- The three renamed helper paths are used by all runtime implementations,
  installation manifests, tests, and documentation.
- The installer migrates only recognized Repo source lines, preserving source
  lines and helper links owned by other projects.
- `~/Projects/Dotfiles/.zshrc` is the physical startup configuration. Identity
  checks accept an equivalent case spelling or directory alias and reject an
  unrelated target. Backup contents are read from that physical file.
- Tests verify zero-based-name backup preservation, suffixes beginning at `.1`,
  selection of `.2` when both earlier names exist, and repeat-install idempotence.
- The full suite includes 31 tests plus per-script and per-runtime subtests.
  Real GUI switching across Spaces remains outside the automated test scope.

The Version 1.8a identity review also rejects a separate hard-linked startup
file: an inode match alone is insufficient for a file that will be replaced
atomically. Accepted aliases must identify the same directory entry.

## Version 1.8a rename review

Verified that the three renamed files are used consistently by the installer,
all repository runtimes, shell functions, and the compatibility test entry
point. All nine scripts retain side-effect-free `--version` handling and
version comments set to `1.8a`. No configuration keys or repository behavior
were changed for this filename-only update.

## Version 1.8a review

Reviewed argument filtering before configuration and terminal focus side effects
in all repository runtimes and shell wrappers. Help and version take precedence.
Checked the configuration visibility shortcut conflict: `-v` now reports the
version; `--visibility` remains available. Added integration coverage for skipped
arguments, first-destination selection, and side-effect-free short versions.

## Version 1.8a option review

Removed the em-dash version alias from all nine scripts and shell functions.
Version output accepts only `-v` and `--version`. Added regression coverage
confirming that an em-dash argument does not select version output.
