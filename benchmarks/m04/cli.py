"""Emit a proposal schema or compile a proposal read on standard input."""
import argparse
from dataclasses import asdict
from pathlib import Path
import sys

from m02.model import MAX_REGIONS

from .builder import Builder, identity, permissions
from .repair import construct
from .schema import MAX_BYTES, PROFILES, Invalid, canonical_json, decode_json, fail, schema


def load_policy(file):
    with file.open("rb") as source:
        payload = decode_json(source.read(MAX_BYTES + 1))
    if type(payload) is not dict or len(payload) > MAX_REGIONS:
        fail("policy_shape", stage="policy")
    return Builder({identity(key, {"region": key}): permissions(values, {"region": key})
                    for key, values in payload.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("schema", "build"))
    parser.add_argument("--profile", choices=PROFILES, required=True)
    parser.add_argument("--policy", type=Path)
    parser.add_argument("--repair", action="store_true")
    args = parser.parse_args()
    if args.operation == "schema":
        sys.stdout.buffer.write(canonical_json(schema(args.profile)) + b"\n")
        return
    if args.policy is None:
        parser.error("build requires --policy")
    try:
        builder = load_policy(args.policy)
        payload = sys.stdin.buffer.read(MAX_BYTES + 1)
        if args.repair:
            try:
                payload = payload.decode("utf-8")
            except UnicodeDecodeError:
                fail("json", stage="syntax")
        result = construct(builder, payload, args.profile, repair=args.repair)
    except Invalid as error:
        sys.stderr.buffer.write(canonical_json(asdict(error.diagnostic)) + b"\n")
        raise SystemExit(1) from None
    if result.error is not None:
        sys.stderr.buffer.write(canonical_json(asdict(result.error)) + b"\n")
        raise SystemExit(1)
    if result.repairs:
        sys.stderr.buffer.write(canonical_json(dict(repairs=result.repairs)) + b"\n")
    sys.stdout.buffer.write(result.artifact.wire() + b"\n")


if __name__ == "__main__":
    main()
