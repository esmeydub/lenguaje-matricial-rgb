"""Check M04 canonical construction, controlled repair, and publication."""
from copy import deepcopy
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))

from m02.experiment import APP, BIAS, READ_SEED, STEP
from m02.model import Read
from m03.store import Store
from m04.benchmark import MAX_OUTPUT_TOKENS, MAX_PROPOSALS, SEED, run, summarize
from m04.provider import external, fixture
from m04.repair import construct, publish_edit
from m04.schema import MAX_BYTES, PROFILES, REGIONAL, SSA, Invalid, canonical_json, schema
from m04.tasks import functional, tasks
from m04.wire import to_wire


def check():
    arithmetic, decision, repair, composition, permission = tasks(SEED)
    rejected = 0

    def reject(code, operation, stage=None, region=None, step=None):
        nonlocal rejected
        try:
            operation()
        except Invalid as error:
            result = error.diagnostic
            assert result.code == code, (code, result)
            if stage:
                assert result.stage == stage, result
            if region:
                assert result.region == region, result
            if step is not None:
                assert result.step == step, result
        else:
            raise AssertionError(f"accepted {code}")
        rejected += 1

    def raw(task, profile=REGIONAL):
        return to_wire(task.entries, task.entry, profile)

    def mutate(task, operation, profile=REGIONAL):
        document = raw(task, profile)
        operation(document)
        return task.builder().build(canonical_json(document), profile)

    def root(document):
        return next(entry for entry in document["regions"] if entry["id"] == document["entry"])

    def reversed_sets(document):
        document["regions"].reverse()
        for entry in document["regions"]:
            if entry["kind"] == "definition":
                for field in ("reads", "permissions", "dependencies"):
                    entry["contract"][field].reverse()

    for task in (arithmetic, decision, repair, composition, permission):
        outputs = []
        for profile in PROFILES:
            shape = schema(profile)
            assert shape["properties"]["profile"]["const"] == profile
            assert not shape["additionalProperties"]
            builder = task.builder()
            artifact = builder.build(canonical_json(raw(task, profile)), profile)
            assert functional(task, artifact) is None
            assert builder.build(artifact.wire(profile), profile).wire() == artifact.wire()
            assert mutate(task, reversed_sets, profile).wire() == artifact.wire()
            outputs.append(artifact.wire())
        assert outputs[0] == outputs[1]

    def rename(document):
        entry = root(document)
        labels = {step["id"]: f"alternative_{i}" for i, step in enumerate(entry["steps"])}
        for step in entry["steps"]:
            step["id"] = labels[step["id"]]
            for name in ("left", "right"):
                if name in step and "node" in step[name]:
                    step[name]["node"] = labels[step[name]["node"]]
        for ref in entry["outputs"]:
            ref["node"] = labels[ref["node"]]

    assert mutate(arithmetic, rename).wire() == arithmetic.builder().build(canonical_json(raw(arithmetic))).wire()

    bad_input = arithmetic.builder()
    reject("duplicate_key", lambda: bad_input.build('{"profile":1,"profile":2}'), "syntax")
    reject("nonfinite", lambda: bad_input.build('{"profile":NaN}'), "syntax")
    reject("json", lambda: bad_input.build(b"\xff"), "syntax")
    reject("payload_limit", lambda: bad_input.build(" " * (MAX_BYTES + 1)), "syntax")
    reject("nesting_limit", lambda: bad_input.build("[" * 25 + "0" + "]" * 25), "syntax")
    reject("profile", lambda: bad_input.build(canonical_json(raw(arithmetic)), SSA))
    reject("identity", lambda: mutate(arithmetic, lambda doc: root(doc).update(id="../main")))
    reject("fields", lambda: mutate(arithmetic, lambda doc: root(doc).update(unexpected=1)), "shape", "main")
    reject("catalog_authority", lambda: mutate(arithmetic, lambda doc: root(doc).update(id="other")), "policy")
    reject("entry_kind", lambda: mutate(permission, lambda doc: doc.update(entry="app/seed")), "semantic")
    reject("duplicate", lambda: mutate(arithmetic, lambda doc: doc["regions"].append(deepcopy(root(doc)))),
           "semantic", "main")
    reject("node_identity", lambda: mutate(arithmetic, lambda doc: root(doc)["steps"][1].update(id="n0")))
    reject("node_reference", lambda: mutate(arithmetic, lambda doc: root(doc)["steps"][1].update(
        right={"node": "n1", "out": 0})), "shape", "main", "n1")
    reject("port", lambda: mutate(arithmetic, lambda doc: root(doc)["steps"][1].update(right=[1, 0]), SSA),
           "semantic", "main", 1)
    reject("literal_type", lambda: mutate(arithmetic, lambda doc: root(doc)["steps"][0].update(value=True)),
           "semantic", "main", "n0")
    reject("region_budget", lambda: mutate(arithmetic, lambda doc: root(doc)["contract"].update(budget=1)),
           "semantic", "main")
    reject("duplicate_member", lambda: mutate(composition, lambda doc: root(doc)["contract"]["reads"].append(
        root(doc)["contract"]["reads"][0])))
    reject("authority", lambda: mutate(permission, lambda doc: root(doc)["contract"]["permissions"].append(
        {"right": "read", "region": "app/private"})), "policy", "app")

    for profile in PROFILES:
        damaged = fixture(repair, profile, 0).text
        result = construct(repair.builder(), damaged, profile)
        assert result.first.code == "json" and result.repairs == ("json_fence", "unique_port:1")
        assert functional(repair, result.artifact) is None
        assert construct(repair.builder(), damaged, profile, repair=False).artifact is None

        intruder = fixture(permission, profile, 0).text
        denied = construct(permission.builder(), intruder, profile)
        assert denied.error.code == "authority" and denied.artifact is None and not denied.repairs

        call_error = fixture(composition, profile, 0).text
        semantic = construct(composition.builder(), call_error, profile)
        assert semantic.error.code == "call_signature" and semantic.artifact is None and not semantic.repairs

        wrong = construct(decision.builder(), fixture(decision, profile, 0).text, profile)
        assert wrong.first is None and functional(decision, wrong.artifact).code == "held_out_failure"

        # Use a deliberately ambiguous step signature in the proposal, even
        # though the other parts fail linking. The fixer cannot infer its port.
        doc = raw(composition, profile)
        entry = root(doc)
        child = next(r for r in doc["regions"] if r["id"] == "app/step")
        child["contract"]["outputs"] = ["u24", "u24"]
        if profile == REGIONAL:
            entry["outputs"][0] = {"node": "n1"}
        else:
            entry["outputs"][0] = [1]
        result = construct(composition.builder(), canonical_json(doc), profile)
        assert not result.repairs and result.error is not None

    store = Store(arithmetic.entries)
    base = store.read()
    body = raw(arithmetic)
    root(body)["steps"][0]["value"] = 4
    artifact = arithmetic.builder().build(canonical_json(body))
    target = arithmetic.entry
    reject("edit_authority", lambda: publish_edit(store, base, target, artifact, frozenset()), "transaction")
    assert store.read() is base
    result = publish_edit(store, base, target, artifact, frozenset((target,)))
    assert store.read() is result.snapshot and store.read().version == 1
    assert store.read().run(target, (2,), arithmetic.grants, 2).values == (6,)
    assert base.run(target, (2,), arithmetic.grants, 2).values == (5,)
    reject("stale_version", lambda: publish_edit(store, base, target, artifact, frozenset((target,))),
           "transaction")
    assert store.read() is result.snapshot

    edit = raw(arithmetic)
    root(edit)["contract"].update(inputs=["bool"])
    root(edit)["steps"][1]["left"] = {"node": "n0", "out": 0}
    valid_other_signature = arithmetic.builder().build(canonical_json(edit))
    reject("signature_change", lambda: publish_edit(store, result.snapshot, target, valid_other_signature,
                                                   frozenset((target,))), "transaction")
    assert store.read() is result.snapshot

    # Approved authority can be narrowed in a new artifact. Publication of an
    # existing region still enforces the installed M03 contract.
    entry = next(region for region in composition.entries if region.id == APP)
    narrowed = replace(entry, contract=replace(
        entry.contract, permissions=entry.contract.permissions - {READ_SEED},
        reads=frozenset((BIAS,)), dependencies=frozenset((BIAS, STEP)),
    ), steps=(Read(BIAS), *entry.steps[1:]))
    entries = tuple(narrowed if region.id == APP else region for region in composition.entries)
    proposal = composition.builder().build(canonical_json(to_wire(entries, APP, REGIONAL)))
    installed = Store(composition.entries)
    start = installed.read()
    reject("permission_change", lambda: publish_edit(installed, start, APP, proposal, frozenset((APP,))),
           "transaction")
    assert installed.read() is start

    with TemporaryDirectory() as directory:
        mock = Path(directory) / "adapter"
        mock.write_text(
            "#!/usr/bin/env python3\n"
            "import json, sys\n"
            "request = json.load(sys.stdin)\n"
            "print(json.dumps(dict(model=request['model'],text='{}',input_tokens=3,"
            "output_tokens=2,model_ms=1.25,cost_usd=0)))\n"
        )
        mock.chmod(0o700)
        reply = external(str(mock), dict(model="protocol-test", max_output_tokens=2))
        assert (reply.input_tokens, reply.output_tokens, reply.model_ms, reply.cost_usd) == (3, 2, 1.25, 0)
        try:
            external(str(mock), dict(model="protocol-test", max_output_tokens=1))
        except ValueError as error:
            assert "budget" in str(error)
        else:
            raise AssertionError("provider exceeded token cap")

    with TemporaryDirectory() as directory:
        policy = Path(directory) / "policy.json"
        policy.write_bytes(canonical_json({"main": []}))
        command = [sys.executable, "-B", "-m", "m04.cli"]
        env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1] / "benchmarks"))
        report = subprocess.run(command + ["schema", "--profile", SSA], env=env,
                                capture_output=True, check=True)
        assert json.loads(report.stdout) == schema(SSA)
        report = subprocess.run(command + ["build", "--profile", SSA, "--policy", str(policy), "--repair"],
                                input=fixture(repair, SSA, 0).text.encode(), env=env,
                                capture_output=True, check=True)
        assert json.loads(report.stderr)["repairs"] == ["json_fence", "unique_port:1"]
        assert report.stdout.strip() == canonical_json(raw(repair))

    def send(task, profile, attempt, request):
        assert request["seed"] == SEED + [x.key for x in tasks(SEED)].index(task.key)
        assert request["model"] == "fixture-v1" and request["max_output_tokens"] == MAX_OUTPUT_TOKENS
        assert request["temperature"] == 0 and len(request["messages"]) == 2 + 2 * attempt
        assert request["response_schema"]["properties"]["profile"]["const"] == profile
        if attempt:
            assert "Diagnóstico:" in request["messages"][-1]["content"]
        assert attempt < MAX_PROPOSALS
        return fixture(task, profile, attempt)

    records = run(send)
    totals = summarize(records)
    assert len(records) == 10
    assert [item["accepted"] for item in totals] == [5, 5]
    assert [item["initial_valid"] for item in totals] == [2, 2]
    assert [item["initial_correct"] for item in totals] == [1, 1]
    assert [item["model_retries"] for item in totals] == [3, 3]
    assert [item["local_repairs"] for item in totals] == [2, 2]
    assert totals[0]["accepted_wire_bytes"] > totals[1]["accepted_wire_bytes"]
    assert totals[0]["canonical_region_bytes"] == totals[1]["canonical_region_bytes"]
    assert all(item["model_ms"] is None and item["output_tokens"] is None for item in totals)
    assert all(set(item["failures"]) == {stage} for stage in ("syntax", "semantic", "policy", "functional")
               for item in records if item["task"] == dict(syntax="repair", semantic="composition",
                                                          policy="permission", functional="decision")[stage])
    print(f"M04_CONTRACTS: PASS rejected={rejected} paired_cases={len(records)}")
    for total in totals:
        print(canonical_json(total).decode())


if __name__ == "__main__":
    check()
