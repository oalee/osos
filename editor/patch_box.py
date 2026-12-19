"""Run only against an operator-supplied, disposable public source export."""
import ctypes
import errno
import json
import os
from pathlib import Path
import re
import resource
import shutil
import socket
import subprocess
import sys
import threading

SLOT = threading.BoundedSemaphore(1)


def check(changes):
    tree = Path(os.environ.get("OSOS_PLATFORM_TREE", ""))
    tests = os.environ.get("OSOS_PLATFORM_TESTS", "").split()
    if (not tree.is_absolute() or tree == Path("/") or tree.resolve() != tree or not tree.is_dir()
            or (tree / ".git").exists() or not tests
            or not all(re.fullmatch(r"tests/test_[a-zA-Z0-9_]+\.py", name)
                       and (tree / name).is_file() for name in tests)):
        raise RuntimeError("Sandbox unavailable")
    # Only the public snapshot and the trusted runner are mounted from the project.
    # No host scratch directory, inherited credentials, proc, home or Git metadata.
    cmd = ["/usr/bin/bwrap", "--unshare-all", "--die-with-parent", "--new-session",
           "--cap-drop", "ALL", "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
           "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
           "--dev", "/dev", "--ro-bind", str(tree), "/source",
           "--ro-bind", str(Path(__file__).resolve()), "/runner.py",
           "--size", str(512 << 20), "--tmpfs", "/work", "--chdir", "/work",
           "/usr/bin/python3", "-IB", "/runner.py", *tests]
    if not SLOT.acquire(False):
        raise OverflowError()
    try:
        result = subprocess.run(cmd, input=json.dumps(changes).encode(), timeout=60, cwd="/",
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                env={"PATH": "/usr/bin:/bin", "HOME": "/work", "TMPDIR": "/work",
                                     "LANG": "C.UTF-8", "GIT_CONFIG_NOSYSTEM": "1"})
    except (OSError, subprocess.TimeoutExpired):
        raise RuntimeError("Sandbox unavailable") from None
    finally:
        SLOT.release()
    if result.returncode == 20:
        raise ValueError("Patch does not apply")
    if result.returncode not in (0, 21):
        raise RuntimeError("Sandbox unavailable")
    return result.returncode == 0


def disconnect():
    """Additional inherited syscall restrictions, including loopback and Unix sockets."""
    lib = ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.restype = ctypes.c_void_p
    ctx = ctypes.c_void_p(lib.seccomp_init(0x7fff0000))  # SCMP_ACT_ALLOW
    if not ctx:
        raise RuntimeError()
    for name in (b"socket", b"socketpair", b"connect", b"io_uring_setup", b"unshare",
                 b"setns", b"ptrace", b"mount", b"bpf"):
        nr = lib.seccomp_syscall_resolve_name(name)
        if nr < 0 or lib.seccomp_rule_add(ctx, 0x50000 | errno.EPERM, nr, 0):
            raise RuntimeError()
    if lib.seccomp_load(ctx):
        raise RuntimeError()
    lib.seccomp_release(ctx)
    try:
        socket.socket().close()
    except PermissionError:
        return
    raise RuntimeError()


def run():
    disconnect()
    for key, limit in ((resource.RLIMIT_CPU, 20), (resource.RLIMIT_AS, 512 << 20),
                       (resource.RLIMIT_FSIZE, 32 << 20), (resource.RLIMIT_NOFILE, 64),
                       (resource.RLIMIT_NPROC, 128), (resource.RLIMIT_CORE, 0)):
        resource.setrlimit(key, (limit, limit))
    changes = json.load(sys.stdin)
    # Reject symlinks, sockets, nested repositories and private files before copying.
    for path in Path("/source").rglob("*"):
        if (path.is_symlink() or not (path.is_file() or path.is_dir())
                or path.name in (".git", "invites.local.txt", ".privacy-words.txt")):
            raise RuntimeError()
    shutil.copytree("/source", ".", dirs_exist_ok=True)
    for diff in changes:
        if subprocess.run(["git", "apply", "--whitespace=nowarn", "-"], input=diff.encode()).returncode:
            return 20
    for test in sys.argv[1:]:
        if subprocess.run(["python3", "-B", test], stdin=subprocess.DEVNULL).returncode:
            return 21
    return 0


if __name__ == "__main__":
    sys.exit(run())
