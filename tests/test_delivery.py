"""Exercise both signal protocols with local, supervised child processes."""
from contextlib import contextmanager
from pathlib import Path
import os
import select
import signal
import subprocess
import sys
import tempfile
import time
import unittest


BUILD = Path(__file__).resolve().parents[1] / "minitalk"
ACK_TIMEOUT = 15
BONUS_END = b"\0C'est la fin.\n"


def read_output(output, offset=0):
    return os.pread(output.fileno(), 131_072, offset)


@contextmanager
def server(binary):
    with tempfile.TemporaryFile() as output:
        with subprocess.Popen([binary], stdout=output, stderr=subprocess.PIPE) as child:
            try:
                deadline = time.monotonic() + ACK_TIMEOUT
                while time.monotonic() < deadline:
                    first_line = read_output(output).split(b"\n", 1)
                    if len(first_line) == 2:
                        if first_line[0] != f"My pid is: {child.pid}".encode():
                            raise AssertionError(first_line[0])
                        yield child, output
                        break
                    if child.poll() is not None:
                        raise AssertionError(f"{binary.name} exited before reporting its PID")
                    time.sleep(0.005)
                else:
                    raise AssertionError(f"{binary.name} did not start in time")
            finally:
                if child.poll() is None:
                    child.send_signal(signal.SIGCONT)
                    child.terminate()
                    try:
                        child.wait(timeout=1)
                    except subprocess.TimeoutExpired:
                        child.kill()


def send(binary, pid, message):
    return subprocess.run(
        [binary, str(pid), message],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=ACK_TIMEOUT,
    )


def payload(output):
    return read_output(output).split(b"\n", 1)[1]


class DeliveryTests(unittest.TestCase):
    def test_mandatory_preserves_raw_bytes_across_sequential_clients(self):
        messages = (b"", "Bonjour café Ω, Pong! 🙂\r\n".encode(), b"A\x01\xffZ")
        with server(BUILD / "server") as (receiver, output):
            for message in messages:
                result = send(BUILD / "client", receiver.pid, message)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, b"")
            self.assertEqual(payload(output), b"".join(messages))
            self.assertIsNone(receiver.poll())

    def test_bonus_preserves_utf8_and_original_end_confirmation(self):
        message = "Défi répété🙂".encode() * 24
        with server(BUILD / "bonus/server_bonus") as (receiver, output):
            result = send(BUILD / "bonus/client_bonus", receiver.pid, message)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(receiver.wait(timeout=ACK_TIMEOUT), 0)
            self.assertEqual(payload(output), message + BONUS_END)

    def test_bonus_empty_message_keeps_terminator_and_confirmation(self):
        with server(BUILD / "bonus/server_bonus") as (receiver, output):
            result = send(BUILD / "bonus/client_bonus", receiver.pid, b"")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(receiver.wait(timeout=ACK_TIMEOUT), 0)
            self.assertEqual(payload(output), BONUS_END)

    def test_busy_server_refuses_another_sender_without_mixing_messages(self):
        # The helper sends a single zero bit, then keeps its sender identity
        # alive. It never relies on timing to occupy the server.
        script = """
import os, signal, sys
signal.signal(signal.SIGUSR1, lambda *_: None)
signal.signal(signal.SIGUSR2, lambda *_: sys.exit(2))
signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGUSR1, signal.SIGUSR2})
os.kill(int(sys.argv[1]), signal.SIGUSR1)
if signal.sigwait({signal.SIGUSR1, signal.SIGUSR2}) != signal.SIGUSR1:
    raise SystemExit(2)
print('owns message', flush=True)
sys.stdin.buffer.read()
"""
        with server(BUILD / "server") as (receiver, output):
            with subprocess.Popen(
                [sys.executable, "-c", script, str(receiver.pid)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
            ) as owner:
                try:
                    ready, _, _ = select.select([owner.stdout], [], [], ACK_TIMEOUT)
                    self.assertTrue(ready, "test sender did not receive its first ACK")
                    self.assertEqual(owner.stdout.readline(), b"owns message\n")
                    result = send(BUILD / "client", receiver.pid, b"cannot interleave")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(b"could not be delivered", result.stderr)
                    self.assertEqual(payload(output), b"")
                finally:
                    owner.stdin.close()
                    try:
                        owner.wait(timeout=1)
                    except subprocess.TimeoutExpired:
                        owner.kill()
            result = send(BUILD / "client", receiver.pid, b"next message")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(payload(output), b"next message")

    def test_paused_server_causes_bounded_failure_in_both_clients(self):
        for folder, client_name, server_name in (
            (BUILD, "client", "server"),
            (BUILD / "bonus", "client_bonus", "server_bonus"),
        ):
            with self.subTest(client=client_name):
                with server(folder / server_name) as (receiver, output):
                    receiver.send_signal(signal.SIGSTOP)
                    waited_pid, status = os.waitpid(receiver.pid, os.WUNTRACED)
                    self.assertEqual(waited_pid, receiver.pid)
                    self.assertTrue(os.WIFSTOPPED(status))
                    result = send(folder / client_name, receiver.pid, b"delay")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(b"could not be delivered", result.stderr)
                    self.assertEqual(payload(output), b"")

    def test_rejects_invalid_process_ids(self):
        for value in ("0", "-1", "+4", "4x", "99999999999999"):
            with self.subTest(pid=value):
                result = send(BUILD / "client", value, b"not sent")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"Missing PID", result.stderr)


if __name__ == "__main__":
    unittest.main()
