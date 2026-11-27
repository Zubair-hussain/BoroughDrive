"""Exercise a running Rust tracker and measure concurrent first-position latency."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from statistics import median, quantiles
from time import perf_counter
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def run(base, clients, output):
    base = base.rstrip("/")
    with urlopen(base + "/api/health", timeout=10) as result:
        assert result.read() == b"boroughsignal-rust"
    fixtures = json.loads(Path("model/parity-fixture.json").read_text())

    def post(features):
        data = json.dumps({"features": features}).encode()
        request = Request(base + "/api/eta", data=data, headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=10) as reply:
            return json.load(reply)["eta_s"]

    for fixture in fixtures:
        assert abs(post(fixture["features"]) - fixture["expected_s"]) < .005
    try:
        post([1])
    except HTTPError as error:
        assert error.code == 400
    else:
        raise AssertionError("Invalid ETA payload was accepted")

    def replay(_):
        start = perf_counter()
        with urlopen(base + "/api/track/0?speed=4", timeout=12) as stream:
            assert "text/event-stream" in stream.headers.get("Content-Type")
            ticks = []
            for line in stream:
                if line.startswith(b"data:"):
                    ticks.append(json.loads(line[5:]))
                    if len(ticks) == 1:
                        first_ms = (perf_counter()-start) * 1000
        assert len(ticks) == 121
        assert ticks[0]["progress"] == 0.0 and ticks[-1]["progress"] == 1.0
        assert all(a["progress"] < b["progress"] for a,b in zip(ticks, ticks[1:]))
        return first_ms

    with ThreadPoolExecutor(max_workers=clients) as workers:
        observed = list(workers.map(replay, range(clients)))
    report = {"status": "passed", "parallel_replays": clients, "ticks_per_replay": 121,
              "p50_first_position_ms": round(median(observed),3),
              "p95_first_position_ms": round(quantiles(observed,n=100,method="inclusive")[94],3),
              "includes": "HTTP connection, request handling, and first SSE event"}
    output.write_text(json.dumps(report,indent=2) + "\n")
    print(json.dumps(report,indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base",default="http://127.0.0.1:8787")
    parser.add_argument("--clients",type=int,default=24)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    if args.clients < 2:
        parser.error("--clients needs at least 2 for p95")
    run(args.base,args.clients,args.out)
