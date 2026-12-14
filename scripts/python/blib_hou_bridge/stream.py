"""Length-prefixed JSON on authenticated, single-flight TCP connections."""
from __future__ import annotations

import http.client
import json
import select
import socket
import struct
import threading
import time
from contextlib import suppress

CAPABILITY = "socket_v1"
UPGRADE = "blib-json-v1"
MAX_REQUEST = 1024 * 1024
MAX_REPLY = 16 * 1024 * 1024
IDLE_SECONDS = 60


def encode(message, limit):
    data = json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(data) > limit:
        raise ValueError("Bridge frame exceeds size limit.")
    return struct.pack("!I", len(data)) + data


def receive(reader, limit):
    prefix = reader.read(4)
    if len(prefix) != 4:
        raise EOFError("Missing frame header")
    length, = struct.unpack("!I", prefix)
    if not 0 < length <= limit:
        raise ValueError("Invalid frame size")
    data = reader.read(length)
    if len(data) != length:
        raise EOFError("Incomplete frame")
    value = json.loads(data.decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object")
    return value


class Channel:
    def __init__(self, session, headers):
        self.session = dict(session)
        self.http = http.client.HTTPConnection("127.0.0.1", session["port"], timeout=1.5)
        try:
            self.http.request("GET", "/stream", headers=dict(headers, Connection="Upgrade", Upgrade=UPGRADE))
            with self.http.getresponse() as reply:
                if reply.status != 101 or reply.getheader("Upgrade") != UPGRADE:
                    raise OSError("Upgrade unavailable")
            self.sock = self.http.sock
            self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self.reader = self.sock.makefile("rb")
        except BaseException:
            self.http.close()
            raise

    def matches(self, session):
        return all(self.session.get(k) == session.get(k)
                   for k in ("session_id", "generation", "port", "host", "token"))

    def ready(self):
        if time.monotonic() - self.used >= IDLE_SECONDS - 5:
            return False
        try:
            # An idle channel must have neither pending bytes nor EOF.
            return not select.select([self.sock], [], [], 0)[0]
        except (OSError, ValueError):
            return False

    def close(self):
        with suppress(OSError):
            self.reader.close()
        self.http.close()


class Pool:
    """Concurrent control calls never queue behind a long host operation."""
    def __init__(self):
        self._lock = threading.Lock()
        self._idle = []
        self.opened = 0
        self.requests = 0

    def live_session(self):
        with self._lock:
            while self._idle:
                channel = self._idle[-1]
                if channel.ready():
                    return dict(channel.session)
                self._idle.pop().close()
        return None

    def _take(self, session, headers):
        with self._lock:
            while self._idle:
                channel = self._idle.pop()
                if channel.matches(session) and channel.ready():
                    return channel
                channel.close()
        channel = Channel(session, headers)
        with self._lock:
            self.opened += 1
        return channel

    def exchange(self, session, headers, method, path, body, timeout, *, control=None):
        """None permits HTTP fallback only before a command frame is sent."""
        try:
            frame = encode({"method": method, "path": path, "body": body}, MAX_REQUEST)
            channel = self._take(session, headers)
        except (OSError, http.client.HTTPException, ValueError):
            return None
        try:
            channel.sock.settimeout(timeout)
            channel.sock.sendall(frame)
            if control is not None and (body or {}).get("wait_ms", 0) > 200:
                # The server pushes the result. Only check local cancellation
                # while waiting, without issuing task status RPCs.
                deadline = time.monotonic() + timeout
                while not select.select([channel.sock], [], [], 0.1)[0]:
                    if control.stop_waiting.is_set() or time.monotonic() >= deadline:
                        raise TimeoutError("Detached from pending task")
            response = receive(channel.reader, MAX_REPLY)
            if type(response.get("ok")) is not bool:
                raise ValueError("Invalid Bridge response")
        except BaseException:
            channel.close()
            raise
        channel.used = time.monotonic()
        with self._lock:
            self.requests += 1
            if len(self._idle) < 2:
                self._idle.append(channel)
            else:
                channel.close()
        return response

    def close(self):
        with self._lock:
            for channel in self._idle:
                channel.close()
            self._idle.clear()

    def __del__(self):
        self.close()
