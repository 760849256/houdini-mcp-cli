"""v0.4 auto negotiation, real loopback framing, durable fallback and fast reads."""
import io
import os
import struct
import threading
import unittest
import uuid
from unittest.mock import patch

from tests import test_task_transport as fixture
from blib_hou_bridge import auth, protocol, stream, tasks
from blib_hou_bridge.connection import Connection
from blib_hou_mcp.server import BridgeMCPAdapter


class FrameTests(unittest.TestCase):
    def test_shelf_upgrade_refreshes_scheduler_and_stream_before_handler(self):
        from blib_hou_bridge import shelf
        with patch.object(shelf.importlib, "reload") as reload_module:
            shelf._reload_service()
        modules = [call.args[0] for call in reload_module.call_args_list]
        for dependency in (stream, tasks):
            self.assertLess(modules.index(dependency), modules.index(shelf.server))

    def test_consecutive_utf8_frames_preserve_boundaries(self):
        frames = [{"name": "测试", "text": "x"*80000}, {"ok": True}]
        reader = io.BytesIO(b"".join(stream.encode(frame, stream.MAX_REQUEST) for frame in frames))
        for frame in frames:
            self.assertEqual(stream.receive(reader, stream.MAX_REQUEST), frame)
        for data, error in ((b"abc", EOFError), (struct.pack("!I", 10) + b"{}", EOFError),
                            (struct.pack("!I", 1025), ValueError), (struct.pack("!I", 2) + b"[]", ValueError)):
            with self.assertRaises(error):
                stream.receive(io.BytesIO(data), 1024)


class StreamTests(unittest.TestCase):
    setUp = fixture.TaskTransportTests.setUp
    tearDown = fixture.TaskTransportTests.tearDown
    block = fixture.TaskTransportTests.block
    finished = fixture.TaskTransportTests.finished

    def test_routed_calls_reuse_authenticated_connection_until_disconnect(self):
        adapter = BridgeMCPAdapter(tool_profile="daily")
        args = {"port": self.bridge.port, "target_instance": self.bridge.session_id}
        with patch.object(auth, "discover_sessions", wraps=auth.discover_sessions) as discover:
            for _ in range(4):
                reply = adapter.call_tool("houdini_context", args)
                self.assertFalse(reply["isError"], reply)
            self.assertEqual(discover.call_count, 1)
        connection = next(iter(adapter._routed_connections.values()))
        self.assertEqual(connection._streams.opened, 1)
        self.assertGreaterEqual(self.bridge.liveness()["transport"]["stream_requests"], 4)
        connection.close()
        fixture.until(lambda: not self.bridge._streams)
        self.assertFalse(adapter.call_tool("houdini_context", args)["isError"])
        self.assertEqual(connection._streams.opened, 2)

    def test_legacy_capabilities_and_operator_override_use_http(self):
        original = self.bridge.liveness

        def old_health():
            health = original()
            health["capabilities"].remove(stream.CAPABILITY)
            return health

        with patch.object(self.bridge, "liveness", old_health):
            self.assertTrue(self.client.call("context", {})["ok"])
            self.assertTrue(self.client.submit_task("selected", {})["ok"])
        with patch.dict(os.environ, {"BLIB_HOU_TRANSPORT": "http"}):
            legacy = Connection(instance=self.bridge.session_id)
            self.assertTrue(legacy.call("context", {})["ok"])
            self.assertTrue(legacy.submit_task("selected", {})["ok"])
        self.assertEqual(self.bridge._stream_count, 0)

    def test_unavailable_upgrade_can_fallback_before_submission(self):
        with patch.object(stream, "Channel", side_effect=OSError("no available stream")):
            reply = self.client.submit_task("set_comment", {"node": self.hou.out.path(), "comment": "http"})
        self.assertEqual(reply["result"]["status"], "succeeded")
        self.assertEqual(self.hou.out.comment(), "http")
        self.assertEqual(self.bridge._stream_count, 0)

    def test_handshake_checks_generation_and_header_and_commands_check_identity(self):
        session = self.client._resolve()
        for name in ("X-Blib-Generation", "X-Blib-Session-Id", "X-Blib-Bridge-Token"):
            headers = self.client._headers(session)
            headers[name] = "wrong"
            with self.assertRaises(OSError):
                stream.Channel(session, headers)
        pool = self.client._streams
        request = protocol.make_request("context", {}, token=session["token"])
        request.update(generation="wrong")
        reply = pool.exchange(session, self.client._headers(session), "POST", "/rpc", request, 2)
        self.assertEqual(reply["error"]["code"], "session_changed")
        request["token"] = "wrong"
        reply = pool.exchange(session, self.client._headers(session), "POST", "/rpc", request, 2)
        self.assertEqual(reply["error"]["code"], "unauthorized")
        self.assertEqual(self.bridge.tasks.list(), [])

    def test_lost_stream_reply_does_not_fall_back_or_repeat_write(self):
        job = str(uuid.uuid4())
        self.assertTrue(self.client.call("health", {})["ok"])
        receive = stream.receive
        main = threading.current_thread()

        def lose_reply(reader, limit):
            reply = receive(reader, limit)
            if threading.current_thread() is main and reply.get("command") == "task_submit":
                raise EOFError("reply lost")
            return reply

        args = {"node": self.hou.out.path(), "comment": "once"}
        with patch.object(self.hou.out, "setComment", wraps=self.hou.out.setComment) as writes:
            with patch.object(stream, "receive", side_effect=lose_reply), \
                    patch.object(self.client, "_http", side_effect=AssertionError("automatic replay")):
                reply = self.client.submit_task("set_comment", args, job_id=job)
            self.assertEqual(reply["result"]["status"], "outcome_unknown")
            self.assertEqual(reply["result"]["job_id"], job)
            self.assertEqual(self.client.task_status(job)["result"]["status"], "succeeded")
            self.assertEqual(writes.call_count, 1)

    def test_server_notifies_long_job_without_status_polls(self):
        job = str(uuid.uuid4())
        with patch.object(self.client, "_task_request", wraps=self.client._task_request) as send:
            result = self.client.submit_task("python_submit", {
                "job_id": job, "code": "import time; time.sleep(.35)"}, job_id=job, wait_ms=2000)
        self.assertEqual(result["result"]["status"], "succeeded")
        self.assertEqual(send.call_count, 1)
        self.assertEqual(self.client._streams.opened, 1)

    def test_inline_read_commits_once_and_explicit_jobs_keep_all_receipts(self):
        adapter = BridgeMCPAdapter(instance=self.bridge.session_id)
        store = self.bridge.tasks.store
        for extra, expected in (({}, ["succeeded"]), ({"job_id": str(uuid.uuid4())}, ["queued", "running", "succeeded"])):
            with patch.object(store, "put", wraps=store.put) as put:
                reply = adapter.call_tool("houdini_inspect", dict(extra, targets=[self.hou.out.path()]))
            self.assertFalse(reply["isError"], reply)
            self.assertEqual([call.args[0]["status"] for call in put.call_args_list], expected)
            job = reply["structuredContent"]["task"]["job_id"]
            self.assertEqual(tasks.local_status(self.bridge.session_id, job)["status"], "succeeded")

    def test_wait_timeout_publishes_read_and_cancellation_prevents_execution(self):
        release = self.block()
        result = BridgeMCPAdapter(instance=self.bridge.session_id).call_tool("houdini_inspect", {
            "targets": [self.hou.out.path()], "wait_ms": 10})["structuredContent"]
        self.assertTrue(result["pending"])
        job = result["result"]["job_id"]
        self.assertEqual(tasks.local_status(self.bridge.session_id, job)["status"], "queued")
        self.assertEqual(self.client.cancel_task(job)["result"]["status"], "cancelled")
        release.set()
        self.assertFalse(self.finished(job)["execution_started"])

    def test_inline_hint_cannot_defer_write_or_cook_admission(self):
        release = self.block()
        for cmd, payload in (("set_comment", {"node": self.hou.out.path(), "comment": "never"}),
                             ("inspect_batch", {"kind": "geometry", "cook": True})):
            job = str(uuid.uuid4())
            self.bridge.submit_task(cmd, payload, job, inline_read=True)
            self.assertEqual(tasks.local_status(self.bridge.session_id, job)["status"], "queued")
            self.bridge.tasks.cancel(job)
        release.set()
