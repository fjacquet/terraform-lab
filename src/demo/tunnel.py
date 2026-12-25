"""The way to private Windows servers: a SOCKS proxy through the bastion, open while the playbooks run."""

import socket
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

PORT = 1234  # also in ansible/inventory/aws/group_vars/windows.yml
ATTEMPTS = 60


def command(bastion_ip: str, private_key: str, known_hosts: Path) -> tuple[str, ...]:
    return (
        "ssh", "-N", "-D", str(PORT),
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


def connect(cmd: tuple[str, ...]) -> subprocess.Popen:
    """A server that just started refuses connections for a while: five minutes of attempts."""
    process = start(cmd)
    for _ in range(ATTEMPTS):
        pause()
        if process.poll() is not None:
            stop(process)
            process = start(cmd)
        elif listening(PORT):
            return process
    stop(process)
    raise TimeoutError(f"cannot open a tunnel through {cmd[-1]}")


@contextmanager
def tunnel(bastion_ip: str, private_key: str, known_hosts: Path) -> Iterator[None]:
    process = connect(command(bastion_ip, private_key, known_hosts))
    try:
        yield
    finally:
        stop(process)
