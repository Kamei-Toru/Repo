#!/usr/bin/env python3
# Version: 2.1a
# Created with assistance from ChatGPT.
"""Report working-tree changes and differences from a GitHub branch."""

import argparse
import calendar
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit


def git(root, *args, online=False):
    env = {key: value for key, value in os.environ.items()
           if key not in {"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE",
                          "GIT_COMMON_DIR", "GIT_PREFIX", "GIT_NAMESPACE",
                          "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"}}
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1",
               GIT_TERMINAL_PROMPT="0",
               GIT_ALLOW_PROTOCOL="https:ssh" if online else "",
               LC_ALL="C")
    result = subprocess.run(
        ["git", "-c", "core.fsmonitor=false", "-C", root, *args], env=env, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if result.returncode:
        # Git diagnostics can include an authenticated URL. Keep those out of reports.
        reason = result.stderr.decode("utf-8", "replace")
        if online:
            if "couldn't find remote ref" in reason:
                reason = "remote branch not found"
            elif any(word in reason.lower() for word in
                     ("authentication", "permission denied", "username", "publickey")):
                reason = "GitHub authentication failed"
            else:
                reason = "GitHub fetch failed (check connectivity and repository access)"
        else:
            reason = reason.strip() or f"Git exited with status {result.returncode}"
        raise ValueError(reason)
    return result.stdout


def line(root, *args):
    return os.fsdecode(git(root, *args).removesuffix(b"\n"))


def error(path, reason):
    print(f"Error {os.fspath(path)!r}: {reason}", file=sys.stderr)


def worktree(path):
    path = Path(path).expanduser()
    # Check the original spelling before abspath collapses '..'.
    if any(part.is_symlink() for part in (*path.parents, path)):
        raise ValueError("symbolic-link path")
    path = Path(os.path.abspath(path))
    if not path.is_dir():
        raise ValueError("not a readable directory")
    with os.scandir(path):
        pass
    if line(path, "rev-parse", "--is-inside-work-tree") != "true":
        raise ValueError("no working tree")
    if not os.path.samefile(path, line(path, "rev-parse", "--show-toplevel")):
        raise ValueError("not a working-tree root")
    return Path(line(path, "rev-parse", "--show-toplevel"))


def configured_root(default):
    try:
        data = (Path(__file__).resolve().parent / "rep.conf").read_text(encoding="utf-8")
    except FileNotFoundError:
        data = ""
    configured = [entry.partition("=")[2] for entry in data.split("\n")
                  if entry.startswith("PROJECTS_DIR=")]
    if len(configured) > 1:
        raise ValueError("duplicate PROJECTS_DIR in rep.conf")
    value = configured[0].removesuffix("\r") if configured else ""
    if not value:
        value = os.environ.get("R_PROJECTS", "")
    if not value:
        return default
    path = Path(value).expanduser()
    if not path.is_absolute():
        raise ValueError("PROJECTS_DIR must be absolute or start with ~/")
    return path


def discover(root, targets, failures):
    def onerror(exc):
        failures.append((exc.filename or root, exc))

    if any(part.is_symlink() for part in (*root.parents, root)):
        failures.append((root, "symbolic-link search root"))
        return
    for base, dirs, files in os.walk(root, onerror=onerror, followlinks=False):
        # Never traverse Git internals. Keep walking child working-tree directories.
        if ".git" in dirs:
            dirs.remove(".git")
            candidate = True
        else:
            candidate = ".git" in files
        if candidate:
            try:
                targets.add(worktree(base))
            except (OSError, ValueError) as exc:
                failures.append((base, exc))


def targets_for(paths):
    fallback = Path.home() / "Projects"
    targets, failures = set(), []
    if paths:
        for path in paths:
            try:
                if not path:
                    raise ValueError("empty repository path")
                targets.add(worktree(path))
            except (OSError, ValueError) as exc:
                failures.append((path, exc))
        if not targets:
            print(f"Searching fallback {os.fspath(fallback)!r}", file=sys.stderr)
            discover(fallback, targets, failures)
    else:
        try:
            root = configured_root(fallback)
        except (OSError, ValueError) as exc:
            failures.append(("rep.conf", exc))
            root = fallback
        discover(root, targets, failures)
        if not targets and os.path.abspath(root) != os.path.abspath(fallback):
            print(f"Searching fallback {os.fspath(fallback)!r}", file=sys.stderr)
            discover(fallback, targets, failures)
    return sorted(targets), failures


KINDS = {"A": "added", "M": "updated", "D": "deleted", "R": "renamed",
         "T": "updated", "U": "unmerged", "C": "copied", "?": "added"}


def report(root, group, code, path, old=None):
    fields = [group, KINDS.get(code, code), root.name, str(root)]
    fields.extend([os.fsdecode(old), os.fsdecode(path)] if old is not None
                  else [os.fsdecode(path)])
    print("\t".join(json.dumps(field, ensure_ascii=True) for field in fields))


def tokens(data):
    return iter(data.split(b"\0")[:-1])


def local_changes(root):
    records = tokens(git(root, "status", "--porcelain=v1", "-z", "--renames",
                         "--untracked-files=all", "--ignore-submodules=dirty"))
    count = 0
    for record in records:
        staged, unstaged = map(chr, record[:2])
        path = record[3:]
        old = next(records) if {staged, unstaged} & {"R", "C"} else None
        if staged == unstaged == "?":
            report(root, "uncommitted/untracked", "?", path)
            count += 1
            continue
        for code, label in ((staged, "staged"), (unstaged, "unstaged")):
            if code != " ":
                report(root, f"uncommitted/{label}", code, path,
                       old if code in {"R", "C"} else None)
                count += 1
    return count


def destination(root, options):
    remote, branch = options.remote, options.branch
    if remote is None:
        local = line(root, "symbolic-ref", "--short", "HEAD")
        remote = line(root, "config", "--get", f"branch.{local}.remote")
        merge = line(root, "config", "--get", f"branch.{local}.merge")
        if not merge.startswith("refs/heads/"):
            raise ValueError("tracking branch is not a remote branch")
        branch = merge[len("refs/heads/"):]
    if not remote or remote == "." or remote.startswith("-"):
        raise ValueError("no usable GitHub remote")
    source = f"refs/heads/{branch}"
    tracking = f"refs/remotes/{remote}/{branch}"
    # Use Git's configured tracking destination for upstreams with custom refspecs.
    if options.remote is None:
        upstream = line(root, "for-each-ref", "--format=%(upstream)", f"refs/heads/{local}")
        if upstream:
            tracking = upstream
    if not tracking.startswith("refs/remotes/"):
        raise ValueError("tracking destination is outside refs/remotes")
    git(root, "check-ref-format", source)
    git(root, "check-ref-format", tracking)
    url = github_url(root, remote)
    return remote, branch, source, tracking, url


def github_url(root, remote):
    if not remote or remote.startswith("-"):
        raise ValueError("invalid remote name")
    url = line(root, "remote", "get-url", "--", remote)
    if re.fullmatch(r"git@github\.com:[^/\s]+/[^/\s]+", url):
        pass
    else:
        parsed = urlsplit(url)
        if (parsed.scheme not in {"https", "ssh"} or parsed.hostname != "github.com"
                or not re.fullmatch(r"/[^/\s]+/[^/\s]+/?", parsed.path)
                or parsed.query or parsed.fragment):
            raise ValueError("remote is not a supported github.com URL")
    return url


def record_path(root, tracking):
    common = Path(line(root, "rev-parse", "--git-common-dir"))
    key = hashlib.sha256(os.fsencode(tracking)).hexdigest()
    return root / common / "gchk" / (key + ".json")


def save_record(path, record):
    if path.parent.is_symlink():
        raise ValueError("acquisition record directory is a symbolic link")
    path.parent.mkdir(exist_ok=True)
    descriptor, name = tempfile.mkstemp(dir=path.parent, prefix=".gchk-")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(record, stream)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def year_boundary(start):
    local = datetime.fromtimestamp(start)
    year = local.year - 1
    day = min(local.day, calendar.monthrange(year, local.month)[1])
    return local.replace(year=year, day=day).timestamp()


def compare(root, options, started):
    head = line(root, "rev-parse", "--verify", "HEAD^{commit}")
    remote, branch, source, tracking, url = destination(root, options)
    path = record_path(root, tracking)
    endpoint = hashlib.sha256(os.fsencode(url)).hexdigest()
    if options.offline:
        if path.is_symlink() or path.parent.is_symlink():
            raise ValueError("acquisition record is a symbolic link")
        record = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(record, dict):
            raise ValueError("invalid acquisition record")
        acquired = record.get("acquired")
        commit = line(root, "rev-parse", "--verify", tracking)
        if (record.get("endpoint") != endpoint or record.get("branch") != branch
                or record.get("commit") != commit):
            raise ValueError("saved acquisition does not match the remote or reference")
        if (type(acquired) not in (int, float)
                or not year_boundary(started) <= acquired <= started):
            raise ValueError("saved acquisition is outside the permitted one-year window")
    else:
        # Ask fetch for its actual resulting object ID, rather than reread a ref
        # that an unrelated Git process could have moved after the fetch.
        fetched = git(root, "-c", "fetch.writeCommitGraph=false", "fetch",
                      "--verbose", "--porcelain", "--no-tags", "--no-prune",
                      "--no-recurse-submodules", "--no-auto-maintenance",
                      "--no-write-fetch-head", "--refmap=", "--", remote,
                      f"+{source}:{tracking}", online=True)
        acquired = time.time()
        matches = [entry.rsplit(b" ", 2)[1].decode("ascii")
                   for entry in fetched.splitlines()
                   if entry.endswith(b" " + os.fsencode(tracking))]
        if len(matches) != 1:
            raise ValueError("could not identify the fetched commit")
        commit = matches[0]
        save_record(path, {"endpoint": endpoint, "branch": branch,
                           "commit": commit, "acquired": acquired})
    changes = file_changes(root, commit, head)
    for code, path, old in changes:
        report(root, "GitHub diff", code, path, old)
    stamp = datetime.fromtimestamp(acquired, timezone.utc).astimezone().isoformat()
    mode = "saved reference" if options.offline else "fresh fetch"
    print(f"Compared {str(root)!r} {remote!r}/{branch!r} {stamp} "
          f"GitHub={commit} local={head} ({mode})")
    return len(changes)


def file_changes(root, base, tip, *, rename=True):
    records = tokens(git(root, "diff", "--no-ext-diff", "--no-textconv",
                         "--name-status", "-z", "-M" if rename else "--no-renames",
                         "--ignore-submodules=none", base, tip, "--"))
    changes = []
    for status in records:
        code = chr(status[0])
        first = next(records)
        if code in {"C", "R"}:
            changes.append((code, next(records), first))
        else:
            changes.append((code, first, None))
    return changes


def fetch_heads(root, remote):
    github_url(root, remote)
    prefix = f"refs/remotes/{remote}/"
    git(root, "check-ref-format", prefix + "main")
    output = git(root, "-c", "fetch.writeCommitGraph=false", "fetch",
                 "--verbose", "--porcelain", "--no-tags", "--no-prune",
                 "--no-recurse-submodules", "--no-auto-maintenance",
                 "--no-write-fetch-head", "--refmap=", "--", remote,
                 f"+refs/heads/*:{prefix}*", online=True)
    heads = {}
    for record in output.splitlines():
        _, commit, ref = record.rsplit(b" ", 2)
        if ref.startswith(os.fsencode(prefix)):
            name = os.fsdecode(ref)[len(prefix):]
            heads[name] = commit.decode("ascii")
    return heads


def local_heads(root):
    output = line(root, "for-each-ref",
                  "--format=%(refname:lstrip=2)%09%(objectname)%09"
                  "%(upstream:remotename)%09%(upstream:remoteref)", "refs/heads")
    return [entry.split("\t") for entry in output.splitlines()]


def branch_base(root, baseline, tip):
    bases = line(root, "merge-base", "--all", baseline, tip).splitlines()
    if len(bases) != 1:
        raise ValueError("no unique merge base")
    return bases[0]


def check_branches(root, options):
    """Return successful checks, changes, and branch-level failures."""
    completed = changes = failures = 0
    snapshots = {}
    branches = local_heads(root)

    def remote_heads(remote):
        if remote not in snapshots:
            try:
                snapshots[remote] = fetch_heads(root, remote)
            except (OSError, ValueError) as exc:
                snapshots[remote] = exc
        snapshot = snapshots[remote]
        if isinstance(snapshot, Exception):
            raise snapshot
        return snapshot

    def check(label, baseline, tip):
        nonlocal completed, changes
        base = branch_base(root, baseline, tip)
        candidates = file_changes(root, base, tip)
        if options.unmerged_main and candidates:
            # Compare exact tree entries, including removals and mode changes.
            different = {path for _, path, _ in file_changes(root, baseline, tip, rename=False)}
            main_edits = {path for _, path, _ in file_changes(root, base, baseline, rename=False)}
            for code, path, old in candidates:
                affected = {path} if old is None else {path, old}
                remaining = affected & different
                if remaining:
                    group = label + (" [needs review]" if remaining & main_edits
                                     else " [not in main]")
                    report(root, group, code, path, old)
                    changes += 1
        else:
            for code, path, old in candidates:
                report(root, label, code, path, old)
                changes += 1
        completed += 1

    if options.unpushed:
        for name, tip, remote, upstream in branches:
            if options.remote is not None and remote != options.remote:
                continue
            label = f"Unpushed {name} -> {remote}/{upstream.removeprefix('refs/heads/')}"
            try:
                if not remote or not upstream.startswith("refs/heads/"):
                    raise ValueError("no remote upstream is configured")
                baseline = remote_heads(remote).get(upstream.removeprefix("refs/heads/"))
                if baseline is None:
                    raise ValueError("upstream branch is absent from the remote")
                check(label, baseline, tip)
            except (OSError, ValueError) as exc:
                failures += 1
                error(root, f"{name}: {exc}")
    else:
        local = {name: tip for name, tip, _, _ in branches}
        groups = [("Local", local)]
        remotes = [options.remote] if options.remote is not None else line(root, "remote").splitlines()
        for remote in remotes:
            try:
                github_url(root, remote)
            except (OSError, ValueError) as exc:
                if options.remote is not None:
                    failures += 1
                    error(root, f"{remote}: {exc}")
                continue
            try:
                groups.append((f"Remote {remote}", remote_heads(remote)))
            except (OSError, ValueError) as exc:
                failures += 1
                error(root, f"{remote}: {exc}")
        for scope, heads in groups:
            if "main" not in heads:
                failures += 1
                error(root, f"{scope}: main is absent")
                continue
            if len(heads) == 1:
                completed += 1
            for name, tip in heads.items():
                if name == "main":
                    continue
                try:
                    check(f"{scope} {name} -> main", heads["main"], tip)
                except (OSError, ValueError) as exc:
                    failures += 1
                    error(root, f"{scope} {name}: {exc}")
    if not completed and not failures:
        failures = 1
        error(root, "no eligible branches")
    return completed, changes, failures


def main():
    started = time.time()
    parser = argparse.ArgumentParser(allow_abbrev=False, description=__doc__)
    parser.add_argument("-v", "--version", action="version", version="gchk.py 2.1a")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--local-only", action="store_true", help="check local changes only (alias: -lo)")
    modes.add_argument("--offline", action="store_true", help="compare using saved data (alias: -off)")
    modes.add_argument("--unpushed", action="store_true",
                       help="check local branches against their GitHub upstreams (alias: -up)")
    modes.add_argument("--unmerged-main", action="store_true",
                       help="check local and GitHub branches against their respective main (alias: -um)")
    parser.add_argument("--remote")
    parser.add_argument("--branch")
    parser.add_argument("paths", nargs="*")
    # Keep all tokens after '--' positional, including names that look like options.
    args = sys.argv[1:]
    boundary = args.index("--") if "--" in args else len(args)
    aliases = {"-lo": "--local-only", "-off": "--offline",
               "-up": "--unpushed", "-um": "--unmerged-main"}
    options = parser.parse_intermixed_args([aliases.get(arg, arg) for arg in args[:boundary]])
    options.paths.extend(args[boundary + 1:])
    branch_mode = options.unpushed or options.unmerged_main
    if branch_mode and (options.branch is not None or options.remote == ""):
        parser.error("branch modes accept an optional --remote and no --branch")
    if not branch_mode and ((options.remote is None) != (options.branch is None)
            or options.remote == "" or options.branch == ""
            or (options.local_only and options.remote is not None)):
        parser.error("specify nonempty --remote and --branch together in a comparison mode")
    targets, failures = targets_for(options.paths)
    for path, exc in failures:
        error(path, exc)
    failed = bool(failures)
    completed = changes = 0
    for root in targets:
        if branch_mode:
            try:
                checks, found, issues = check_branches(root, options)
                completed += checks
                changes += found
                failed |= bool(issues)
            except (OSError, ValueError, StopIteration) as exc:
                failed = True
                error(root, f"branch check failed: {exc}")
            if options.unmerged_main:
                continue
        try:
            changes += local_changes(root)
            completed += 1
        except (OSError, ValueError, StopIteration) as exc:
            failed = True
            error(root, f"local check failed: {exc}")
        if not options.local_only and not branch_mode:
            try:
                changes += compare(root, options, started)
                completed += 1
            except (OSError, ValueError, StopIteration) as exc:
                failed = True
                error(root, f"comparison unavailable: {exc}")
    if failed:
        print("Check incomplete.", file=sys.stderr)
        return 1 if completed else 2
    if not targets:
        print("No repositories found.", file=sys.stderr)
        return 3
    if not changes:
        print("No changes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
