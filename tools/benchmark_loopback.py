"""Measure stdio, port routing, loopback transport and durable jobs without a Houdini GUI."""
import argparse
import json
import math
import os
from pathlib import Path
import statistics
import sys
import tempfile
import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests.test_task_transport import FakeHou, Pipe, server, state


def measure(service, client, samples):
    route = {"port": service.port, "target_instance": service.session_id}
    scenarios = {
        "context": {},
        "inspect": {"targets": ["/obj/geo1/OUT"], "fields": ["path", "type"]},
        "edit": {"steps": [{"command": "set_parm", "payload": {
            "node": "/obj/geo1/OUT", "parm": "tx", "value": 1}}]},
    }
    results = {}
    for name, args in scenarios.items():
        timings = []
        for i in range(samples + 5):
            if name == "context":
                service._main_tick()  # Simulate the cached GUI snapshot outside the timed call.
            elif name == "edit":
                args["steps"][0]["payload"]["value"] = i % 5
            start = time.perf_counter()
            client.tool(i + 1, "houdini_" + name, dict(args, **route))
            response = client.receive(i + 1)["result"]["structuredContent"]
            elapsed = (time.perf_counter() - start) * 1000
            if not response["ok"] or response.get("pending"):
                raise RuntimeError(response)
            if name == "edit" and not response["result"]["verified"]:
                raise RuntimeError("Unverified edit")
            if name == "context" and "context_cache" not in response["result"]:
                raise RuntimeError("Missing context snapshot")
            if i >= 5:
                timings.append(elapsed)
        results[name] = {"p50_ms": round(statistics.median(timings), 3),
                         "p95_ms": round(sorted(timings)[math.ceil(samples * .95) - 1], 3)}
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=50)
    args = parser.parse_args()
    if args.samples < 1:
        parser.error("samples must be positive")
    if "hou" in sys.modules:
        parser.error("Run this benchmark in standalone Python.")
    hou = FakeHou()
    hou.hipFile.basename = hou.hipFile.name
    hou.isUIAvailable = lambda: False
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"BLIB_HOU_RUNTIME_DIR": tmp}), \
            patch.dict(sys.modules, {"hou": hou}):
        service = server.BridgeServer()
        state.set_read_only(False)
        service.start()
        try:
            client = Pipe(service.session_id)
            try:
                result = measure(service, client, args.samples)
            finally:
                client.close()
        finally:
            service.stop()
        print(json.dumps({"samples": args.samples, "host": "FakeHou", "results": result}, indent=2))


if __name__ == "__main__":
    main()
