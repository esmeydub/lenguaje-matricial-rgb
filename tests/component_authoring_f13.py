"""Contracts for the component builder, repair boundary and provider comparison."""
from dataclasses import replace
from pathlib import Path
import json
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks/f13"))
import compare
from authoring import assemble, load_task, read, schema
from m04.provider import Reply


def negatives():
    base = read(compare.BASE)
    folder = compare.EXAMPLES / "extra"
    task = load_task(folder / "task.json")
    raw = (folder / "structured.json").read_text()
    text = (folder / "textual.py").read_text()

    def check(draft, mode, code, location=None, *, repair=True, task=task):
        candidate, system, diagnostic, edits = assemble(draft, mode, task, base, repair)
        assert candidate is None and system is None
        assert diagnostic.code == code and diagnostic.location == location, diagnostic
        return edits

    bad = (
        (raw.replace('"primero"]', '"futuro"]'), "structured", "unknown_reference", "cotizado_primero"),
        (raw.replace('"importe"', '"privado"', 1), "structured", "call_not_allowed", "cotizado_primero"),
        (raw.replace('"primero"]', ']'), "structured", "call_signature", "cotizado_primero"),
        (raw.replace('{"steps":', '{"steps":[],"steps":'), "structured", "duplicate_key", "steps"),
        ('{"steps":[{"id":"valor","op":"literal","value":' + '1'*5000 + '}],"result":["valor"]}',
         "structured", "invalid_json_number", None),
        (raw.replace('"id":"subtotal"', '"id":"primero"'), "structured", "duplicate_node", "primero"),
        (text.replace("importe(primero)", "importe()"), "textual", "call_signature", 2),
        (text.replace("importe(primero)", "privado(primero)"), "textual", "call_not_allowed", 2),
        (text.replace("    return", "    import os\n    return"), "textual", "text_statement", 2),
        ("import os\n" + text, "textual", "text_function", None),
        (text.replace("total_extra", "otra"), "textual", "text_signature", 1),
        (raw[:-5], "structured", "invalid_json", 1),
    )
    for draft, mode, reason, loc in bad:
        check(draft, mode, reason, loc)
    for draft, mode, language, code in ((raw, "structured", "json", "invalid_json"),
                                        (text, "textual", "python", "invalid_python")):
        fenced = f"```{language}\n{draft.rstrip()}\n```"
        check(fenced, mode, code, 1, repair=False)
        emitted, system, diagnostic, edits = assemble(fenced, mode, task, base, True)
        assert emitted and system and diagnostic is None and edits == ["remove_single_fence"]
        assert compare.verify("extra", task, system) == (64, None)
    edit = compare.EXAMPLES / "actualizar"
    edit_task = load_task(edit / "task.json")
    reduced_authority = 'def total(primero, segundo):\n    return primero + segundo\n'
    check(reduced_authority, "textual", "unused_import", task=edit_task)
    check((edit / "textual.py").read_text(), "textual", "budget_change", task=replace(edit_task, budget=21))
    assert schema(task)["additionalProperties"] is False


def verified_retries():
    requests = []

    def simulated(_, request):
        requests.append(request)
        task_num = request["seed"] - 130017
        name = tuple(compare.TASKS)[task_num]
        is_structured = request["response_schema"] is not None
        filename = "structured.json" if is_structured else "textual.py"
        good = (compare.EXAMPLES / name / filename).read_text()
        if len(request["messages"]) == 2:
            return Reply("{}", output_tokens=1)
        assert "diagnóstico" in request["messages"][-1]["content"]
        assert "component" in request["messages"][-1]["content"]
        return Reply(good, output_tokens=100)

    with patch.object(compare, "external", simulated):
        report = compare.paired("fixture", "fixture")
    assert len(requests) == 16
    assert all(r["model"] == "fixture" and r["temperature"] == 0 and
               r["max_output_tokens"] == 1024 for r in requests)
    for metrics in report["summary"].values():
        assert metrics["first_pass"] == 0 and metrics["final_pass"] == 4 and metrics["attempts"] == 8


def actual_author():
    report = compare.paired()
    for metrics in report["summary"].values():
        assert metrics["first_pass"] == 4 and metrics["vectors"] == 256
    for name in compare.TASKS:
        hashes = {row["attempts"][0]["catalog_sha256"] for row in report["campaigns"] if row["task"] == name}
        assert len(hashes) == 1 and None not in hashes


if __name__ == "__main__":
    negatives()
    verified_retries()
    actual_author()
    print("MRG_F13_CONTRACTS: PASS fenced_repairs=2 paired_task_count=4 fixture_retries=8")
