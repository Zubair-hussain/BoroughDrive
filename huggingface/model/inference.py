"""Run one finite BoroughSignal feature vector using only the Python standard library."""
import argparse
import json
import math
import struct
from pathlib import Path


def float32(value):
    return struct.unpack("f", struct.pack("f", value))[0]


def predict(model, features):
    if len(features) != len(model["features"]) or not all(math.isfinite(x) for x in features):
        raise ValueError("Use seven finite values in model feature order")
    total = model["base"]
    for tree in model["trees"]:
        index = 0
        while True:
            feature, threshold, left, right, value, is_leaf, _ = tree[index]
            if is_leaf:
                total += value
                break
            candidate = features[feature]
            goes_left = (float32(candidate) < float32(threshold) if model["comparison"] == "lt"
                         else candidate <= threshold)
            index = left if goes_left else right
    return total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="eta-model.json", type=Path)
    parser.add_argument("features", nargs=7, type=float)
    args = parser.parse_args()
    result = predict(json.loads(args.model.read_text()), args.features)
    print(json.dumps({"eta_s": result}))
