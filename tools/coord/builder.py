"""Trusted Git operations outside the builder's mount namespace."""
from contextlib import contextmanager
from pathlib import Path
import shutil
import subprocess


def git(cwd, *args):
    return subprocess.check_output(
        ["git", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false",
         "-C", cwd, *args], text=True, stderr=subprocess.STDOUT).rstrip("\n")


class Work:
    def __init__(self, root, coord, name):
        self.root = root
        self.coord = coord
        self.name = name
        self.ref = "codex/" + name.lower()
        self.path = root.parent / ("osos-codex-" + name.lower())
        self.bundle = coord / (name + ".bundle")
        self.gitdir = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"))

    def prepare(self):
        if self.path.exists() or self.bundle.exists() or self.bundle.is_symlink():
            raise ValueError("existing checkout or bundle, manual handoff required")
        self.base = git(self.root, "rev-parse", "--verify", "refs/heads/main")
        git(self.root, "worktree", "add", "-b", self.ref, self.path, self.base)

    @contextmanager
    def scratch(self):
        # Refuse reuse. Remove only the directory we created after the agent exits.
        directory = self.path.parent / ("osos-scratch-" + self.name.lower())
        directory.mkdir(mode=0o700)
        try:
            yield
        finally:
            shutil.rmtree(directory)

    def command(self, who, effort):
        # Build a fresh filesystem view. Never bind the host root, bus, production
        # home, shared Git directory, queue or sibling checkouts into the builder.
        binary = shutil.which(who)
        if not binary:
            raise FileNotFoundError(who)
        home = self.coord / "builder-home"
        if not home.is_dir() or home.is_symlink():
            raise ValueError("missing dedicated builder-home")
        wt = self.path
        cmd = ["/usr/bin/bwrap", "--die-with-parent", "--new-session", "--unshare-all", "--share-net",
               "--clearenv", "--setenv", "HOME", "/builder", "--setenv", "PATH", "/usr/bin",
               "--setenv", "LANG", "C.UTF-8", "--setenv", "GIT_ALLOW_PROTOCOL", "",
               "--ro-bind", "/usr", "/usr", "--ro-bind", "/etc", "/etc",
               "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/run",
               "--bind", home, "/builder", "--bind", wt, wt,
               "--dir", self.gitdir, "--dir", self.coord,
               "--ro-bind", Path(binary).resolve(), "/agent", "--chdir", wt]
        for alias in ("bin", "sbin", "lib", "lib64"):
            cmd.extend(["--symlink", "usr/" + alias, "/" + alias])
        scratch = wt.parent / ("osos-scratch-" + self.name.lower())
        cmd.extend(["--bind", scratch, scratch, "--symlink", scratch, "/tmp", "--setenv", "TMPDIR", str(scratch)])
        for file in ("PROTOCOL.md", "CLAUDE.md", "CODEX.md"):
            cmd.extend(["--ro-bind", self.coord / file, self.coord / file])
        # Hide both executable and interpreter access to the release scripts.
        for item in (wt / ".git", wt / "publish.sh", wt / "tools/promote_staging.sh",
                     wt / "tools/mirror_projects.py", wt / "tools/release.py", wt / "tools/release_filter.sh",
                     Path("/usr/bin/systemctl"), Path("/usr/sbin/service"),
                     *Path("/usr/bin").glob("git*")):
            if item.exists() and not item.is_symlink():
                cmd.extend(["--ro-bind", "/dev/null", item])
        for folder in (wt / "deploy", Path("/usr/lib/git-core")):
            if folder.exists():
                cmd.extend(["--tmpfs", folder, "--remount-ro", folder])
        cmd.append("/agent")
        if who == "claude":
            cmd.extend(["-p", "--output-format", "stream-json", "--verbose", "--restricted",
                        "--strict-mcp-config", "--permission-mode", "acceptEdits",
                        "--tools", "Read,Edit,Write,Glob,Grep,Bash",
                        "--settings", '{"sandbox":{"enabled":true,"failIfUnavailable":true,'
                        '"allowUnsandboxedCommands":false,"network":{"allowedDomains":[]}}}'])
        else:
            cmd.extend(["exec", "-m", "gpt-6.3-astra", "-c", "model_reasoning_effort=" + effort,
                        "--skip-git-repo-check", "-s", "workspace-write", "-C", wt,
                        "--add-dir", self.gitdir, "--add-dir", self.coord,
                        "--ignore-user-config", "--ephemeral", "-"])
        return list(map(str, cmd))

    def finish(self, files):
        wt = self.path
        if (git(wt, "symbolic-ref", "HEAD") != "refs/heads/" + self.ref
                or git(wt, "rev-parse", "HEAD") != self.base):
            raise ValueError("unexpected HEAD")
        changes = git(wt, "status", "--porcelain=v1", "--no-renames", "-z", "-uall")
        paths = [entry[3:] for entry in changes.split("\0") if entry]
        if not paths:
            raise ValueError("no draft changes")
        scopes = [Path(f) for f in files]
        for item in paths:
            path = Path(item)
            if (not any(path == p or p in path.parents for p in scopes)
                    or path.name in {"invites.local.txt", ".privacy-words.txt", "users.local.json"}
                    or path.parts[0] in {"deploy", "publish.sh"} or (wt / path).is_symlink()):
                raise ValueError("out-of-scope or unsafe change")
        git(wt, "--literal-pathspecs", "add", "-A", "--", *paths)
        git(wt, "diff", "--cached", "--check")
        git(wt, "commit", "-m", f"{self.name} builder handoff",
            "-m", "AI draft, not reviewed by a person.")
        git(wt, "bundle", "create", self.bundle, "refs/heads/" + self.ref, "^" + self.base)
        git(wt, "bundle", "verify", self.bundle)
        return f"{self.base}..{git(wt, 'rev-parse', 'HEAD')} {self.bundle.name}"
