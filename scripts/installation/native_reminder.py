"""Experimental typed identity. No native ownership is admitted to production."""

from dataclasses import dataclass
import hashlib
import ntpath
import os
from pathlib import Path
import posixpath
import stat


def _fingerprint(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _snapshot(path):
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or (
        getattr(before, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ValueError("native executable is not a direct regular file")
    witness = _fingerprint(before)
    with path.open("rb") as stream:
        opened = _fingerprint(os.fstat(stream.fileno()))
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if _fingerprint(os.fstat(stream.fileno())) != opened:
            raise ValueError("native executable changed while reading")
    if _fingerprint(path.lstat()) != witness:
        raise ValueError("native executable changed while reading")
    return witness, digest



@dataclass(frozen=True)
class NativeInvocation:
    """One candidate authorized by an already verified retained bundle owner."""

    executable: Path
    marker: str
    selector: str
    event: str
    matcher: str | None
    identity: tuple[tuple[int, ...], str]

    @classmethod
    def bind(cls, *, executable, marker, selector, event, matcher, expected_digest):
        if not executable.is_absolute() or executable.resolve(strict=True) != executable:
            raise ValueError("native executable is not a direct absolute path")
        identity = _snapshot(executable)
        if identity[-1] != expected_digest:
            raise ValueError("native executable differs from retained evidence")
        return cls(executable, marker, selector, event, matcher, identity)

    def matches(self, event, matcher, argv, host):
        """Compare the complete invocation without normalizing selector bytes."""
        if host not in {"posix", "windows"}:
            raise ValueError("unsupported native invocation host")
        path = ntpath if host == "windows" else posixpath
        return (
            self.event == event
            and self.matcher == matcher
            and len(argv) == 2
            and path.isabs(argv[0])
            and path.normcase(path.normpath(argv[0]))
            == path.normcase(path.normpath(str(self.executable)))
            and argv[1] == self.selector
        )

    def recheck(self):
        if self.executable.resolve(strict=True) != self.executable:
            raise ValueError("native executable is no longer a direct path")
        if _snapshot(self.executable) != self.identity:
            raise ValueError("native executable changed after binding")
