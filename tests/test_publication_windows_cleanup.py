"""Windows asynchronous cleanup uses one deadline and does not wait on a cancelled inner task."""
import asyncio
import importlib.util
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
OWNER = ROOT / "scripts/universal-hooks/scripts/check-publication-safety.py"


def load_scanner():
    sys.path.insert(0, str(OWNER.parent))
    try:
        spec = importlib.util.spec_from_file_location("windows_cleanup_scanner", OWNER)
        scanner = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = scanner
        spec.loader.exec_module(scanner)
        return scanner
    finally:
        sys.path.pop(0)


async def probe(cancel_close):
    scanner = load_scanner()
    deadlines = []

    class Job:
        pid = 1

        def settle(self, deadline, *, terminate):
            assert terminate
            deadlines.append(deadline)
            return SimpleNamespace(complete=True, direct_exit_code=0)

        def poll(self):
            return 0

    class Process(scanner._WindowsOwnedAsyncProcess):
        async def close_io(self, deadline=None):
            deadlines.append(deadline)
            if cancel_close:
                raise asyncio.CancelledError
            return True

    process = Process(Job(), [], None, None, None)
    start = time.monotonic()
    result = await scanner._settle_owned_async_process(process, None, None, 0.2)
    assert deadlines[0] == deadlines[1], deadlines
    assert start < deadlines[0] <= time.monotonic() + 0.2
    assert result is (not cancel_close), result


@unittest.skipUnless(sys.platform == "win32", "Windows process adapter")
class TestPublicationWindowsCleanup(unittest.TestCase):
    def test_launch_failure_keeps_its_cause_and_reclaims_open_stream(self):
        scanner = load_scanner()

        class Stream:
            closed = False

            def read(self, _size):
                return b""

            def close(self):
                self.closed = True

        class Job:
            def take_stdout_fd(self):
                return 42

            def take_stderr_fd(self):
                raise OSError("fixture pipe setup failed")

            def settle(self, deadline, *, terminate):
                self.deadline = deadline
                self.terminate = terminate
                raise RuntimeError("fixture Job cleanup failed")

            def close(self):
                raise RuntimeError("fixture Job cleanup failed")

        job, stream = Job(), Stream()
        with patch.object(scanner, "_windows_job_argv", return_value=("fixture",)), \
             patch.object(scanner.WindowsJobOwnerV1, "launch", return_value=job), \
             patch.object(scanner.os, "fdopen", return_value=stream):
            with self.assertRaisesRegex(OSError, "fixture pipe setup failed") as caught:
                scanner._run_windows_owned_process(["fixture"], text=False, timeout=1.0, env=None)
        self.assertTrue(stream.closed)
        self.assertTrue(job.terminate)
        self.assertIsInstance(job.deadline, float)
        self.assertIn("owned Job cleanup incomplete", caught.exception.__notes__)

    def test_cleanup_failure_cannot_return_success_with_ambient_exception(self):
        scanner = load_scanner()

        class Stream:
            def __init__(self, fail):
                self.fail = fail
                self.close_called = False

            def read(self, _size):
                return b""

            def close(self):
                self.close_called = True
                if self.fail:
                    raise OSError("fixture output close failed")

        class Job:
            def take_stdout_fd(self):
                return 42

            def take_stderr_fd(self):
                return 43

            def wait(self, _deadline):
                return 0

            def settle(self, _deadline, *, terminate):
                return SimpleNamespace(complete=terminate)

        streams = (Stream(True), Stream(False))
        try:
            raise LookupError("ambient caller exception")
        except LookupError:
            with patch.object(scanner, "_windows_job_argv", return_value=("fixture",)), \
                 patch.object(scanner.WindowsJobOwnerV1, "launch", return_value=Job()), \
                 patch.object(scanner.os, "fdopen", side_effect=streams):
                with self.assertRaisesRegex(RuntimeError, "owned Job cleanup incomplete"):
                    scanner._run_windows_owned_process(["fixture"], text=False, timeout=1.0, env=None)
        self.assertTrue(all(stream.close_called for stream in streams))

    def test_one_deadline(self):
        asyncio.run(probe(False))

    def test_independent_inner_cancellation_is_incomplete_cleanup(self):
        proc = subprocess.run([sys.executable, "-B", __file__, "cancelled-probe"],
                              timeout=10, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    if sys.argv[1:] == ["cancelled-probe"]:
        asyncio.run(probe(True))
    else:
        unittest.main()