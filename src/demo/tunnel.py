"""The way to private Windows servers: a SOCKS proxy through the bastion, open while the playbooks run."""

import socket
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

ATTEMPTS = 60


def free_port() -> int:
    """One per build: two demos on the same port would configure the servers of one another."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def command(
    port: int, bastion_ip: str, private_key: str, known_hosts: Path
) -> tuple[str, ...]:
    return (
        "ssh", "-N", "-D", str(port),
        "-i", private_key,
        "-o", "ExitOnForwardFailure=yes",
        "-o", "ConnectTimeout=5",
        "-o", "ServerAliveInterval=30",
        "-o", "StrictHostKeyChecking=accept-new",
        "-o", f"UserKnownHostsFile={known_hosts}",
        f"admin@{bastion_ip}",
    )  # fmt: skip


def start(cmd: tuple[str, ...]) -> subprocess.Popen:
    return subprocess.Popen(cmd, stdin=subprocess.DEVNULL)


def listening(port: int) -> bool:
    with socket.socket() as probe:
        probe.settimeout(1)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def pause() -> None:
    time.sleep(5)


def stop(process: subprocess.Popen) -> None:
    process.terminate()
    process.wait()


def connect(cmd: tuple[str, ...], port: int) -> subprocess.Popen:
    """A server that just started refuses connections for a while: five minutes of attempts."""
    process = start(cmd)
    for _ in range(ATTEMPTS):
        pause()
        if process.poll() is not None:
            stop(process)
            process = start(cmd)
        elif listening(port):
            return process
    stop(process)
    raise TimeoutError(f"cannot open a tunnel through {cmd[-1]}")


@contextmanager
def tunnel(bastion_ip: str, private_key: str, known_hosts: Path) -> Iterator[int]:
    """Its port."""
    port = free_port()
    process = connect(command(port, bastion_ip, private_key, known_hosts), port)
    try:
        yield port
    finally:
        stop(process)
