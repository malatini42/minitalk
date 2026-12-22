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


@contextmanager
def partial_sender(receiver):
    # Hold a single acknowledged bit without sending the rest of the byte.
    script = """import os, signal, sys
signal.signal(signal.SIGUSR1, lambda *_: None)
signal.signal(signal.SIGUSR2, lambda *_: sys.exit(2))
signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGUSR1, signal.SIGUSR2})
os.kill(int(sys.argv[1]), signal.SIGUSR1)
if signal.sigwait({signal.SIGUSR1, signal.SIGUSR2}) != signal.SIGUSR1:
    raise SystemExit(2)
print('owns message', flush=True)
sys.stdin.buffer.read()
"""
    with subprocess.Popen(
        [sys.executable, "-c", script, str(receiver.pid)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
    ) as owner:
        try:
            ready, _, _ = select.select([owner.stdout], [], [], ACK_TIMEOUT)
            if not ready or owner.stdout.readline() != b"owns message\n":
                raise AssertionError("sender did not receive its first ACK")
            yield owner
        finally:
            owner.stdin.close()
            try:
                owner.wait(timeout=1)
            except subprocess.TimeoutExpired:
                owner.kill()


class DeliveryTests(unittest.TestCase):
    def test_c_decoder_handles_every_byte_and_stops_after_bonus(self):
        result = subprocess.run([BUILD.parent / "tests/decoder"], capture_output=True, timeout=3)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, bytes(range(1, 256)) + BONUS_END)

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
        with server(BUILD / "server") as (receiver, output):
            with partial_sender(receiver):
                result = send(BUILD / "client", receiver.pid, b"cannot interleave")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"could not be delivered", result.stderr)
                self.assertEqual(payload(output), b"")
            result = send(BUILD / "client", receiver.pid, b"next message")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(payload(output), b"next message")

    def test_idle_sender_cannot_block_a_new_message_forever(self):
        for folder, client, executable, suffix in (
            (BUILD, "client", "server", b""),
            (BUILD / "bonus", "client_bonus", "server_bonus", BONUS_END),
        ):
            with self.subTest(client=client), server(folder / executable) as (receiver, output):
                with partial_sender(receiver) as owner:
                    time.sleep(4.2)
                    result = send(folder / client, receiver.pid, b"fresh")
                    self.assertIsNone(owner.poll())
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(payload(output), b"fresh" + suffix)

    def test_short_pause_never_silently_truncates_a_message(self):
        with server(BUILD / "server") as (receiver, output):
            receiver.send_signal(signal.SIGSTOP)
            self.assertTrue(os.WIFSTOPPED(os.waitpid(receiver.pid, os.WUNTRACED)[1]))
            message = "À bientôt 🙂".encode() * 8
            with subprocess.Popen(
                [BUILD / "client", str(receiver.pid), message], stderr=subprocess.PIPE,
            ) as client:
                try:
                    time.sleep(0.06)
                    self.assertIsNone(client.poll())
                    receiver.send_signal(signal.SIGCONT)
                    status = client.wait(timeout=ACK_TIMEOUT)
                    if sys.platform == "darwin" and status == 1:
                        # Darwin can lose si_pid for a signal pending across SIGSTOP.
                        # Retrying an unconfirmed bit could duplicate it.
                        self.assertIn(b"could not be delivered", client.stderr.read())
                        self.assertEqual(payload(output), b"")
                    else:
                        self.assertEqual(status, 0)
                        self.assertEqual(payload(output), message)
                    before = payload(output)
                    retry = send(BUILD / "client", receiver.pid, b"next")
                    self.assertEqual(retry.returncode, 0, retry.stderr)
                    self.assertEqual(payload(output), before + b"next")
                finally:
                    if client.poll() is None:
                        client.kill()

    def test_server_stops_if_it_cannot_print_its_pid(self):
        for binary in ("server", "bonus/server_bonus"):
            read_fd, write_fd = os.pipe()
            os.close(read_fd)
            with self.subTest(binary=binary), os.fdopen(write_fd, "wb") as broken:
                result = subprocess.run([BUILD / binary], stdout=broken,
                                        stderr=subprocess.PIPE, timeout=2)
                self.assertEqual(result.returncode, 1)
                self.assertIn(b"output", result.stderr)

    def test_client_argument_errors(self):
        for binary in ("client", "bonus/client_bonus"):
            for args, expected in (([], b"Usage"), (["0"], b"Missing message"),
                                   (["0", "hello", "extra"], b"Usage")):
                with self.subTest(binary=binary, args=args):
                    result = subprocess.run([BUILD / binary, *args], capture_output=True, timeout=2)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(expected, result.stderr)

    def test_server_rejects_unexpected_arguments(self):
        for binary in ("server", "bonus/server_bonus"):
            with self.subTest(binary=binary):
                result = subprocess.run([BUILD / binary, "unexpected"],
                                        capture_output=True, timeout=2)
                self.assertEqual(result.returncode, 1)
                self.assertIn(b"Usage", result.stderr)
                self.assertEqual(result.stdout, b"")

    def test_server_reports_a_closed_output_pipe(self):
        for binary in ("server", "bonus/server_bonus"):
            with self.subTest(binary=binary):
                with subprocess.Popen([BUILD / binary], stdout=subprocess.PIPE,
                                      stderr=subprocess.PIPE) as receiver:
                    try:
                        self.assertTrue(select.select([receiver.stdout], [], [], 3)[0])
                        self.assertIn(str(receiver.pid).encode(), receiver.stdout.readline())
                        receiver.stdout.close()
                        result = send(BUILD / "client", receiver.pid, b"lost")
                        self.assertEqual(result.returncode, 1)
                        self.assertEqual(receiver.wait(timeout=2), 1)
                        self.assertIn(b"output", receiver.stderr.read())
                    finally:
                        if receiver.poll() is None:
                            receiver.kill()

    def test_all_nonzero_bytes_in_both_modes(self):
        for folder, client, executable, suffix in (
            (BUILD, "client", "server", b""),
            (BUILD / "bonus", "client_bonus", "server_bonus", BONUS_END),
        ):
            with self.subTest(client=client), server(folder / executable) as (receiver, output):
                message = bytes(range(1, 256))
                result = send(folder / client, receiver.pid, message)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(payload(output), message + suffix)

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
                    start = time.monotonic()
                    result = send(folder / client_name, receiver.pid, b"delay")
                    self.assertGreaterEqual(time.monotonic() - start, 4)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(b"could not be delivered", result.stderr)
                    self.assertEqual(payload(output), b"")

    def test_rejects_invalid_process_ids(self):
        for value in ("", "0", "000", "-1", "+4", "4x", " 4", "4 ", "4.5", "4\n",
                      "2147483648", "0002147483648", "99999999999999", "9" * 1000):
            with self.subTest(pid=value):
                result = send(BUILD / "client", value, b"not sent")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"Invalid PID", result.stderr)


if __name__ == "__main__":
    unittest.main()
