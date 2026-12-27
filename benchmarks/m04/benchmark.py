"""Compare paired regional and SSA proposals under the same task budgets."""
import argparse
from dataclasses import asdict
import json
from time import perf_counter_ns

from .provider import external, fixture
from .repair import construct
from .schema import MAX_BYTES, PROFILES, REGIONAL, schema
from .tasks import functional, tasks

MAX_PROPOSALS = 2
MAX_OUTPUT_TOKENS = 3072
SEED = 4016


def request_for(task, profile, model, history, seed):
    form = ("Usa IDs locales por instrucción y referencias simbólicas."
            if profile == REGIONAL else "Usa referencias SSA [paso,puerto]; null para entrada.")
    system = ("Emite un objeto conforme al esquema indicado en response_schema. " + form
              + " Rutas separadas por /. Los puertos y pasos tienen base cero. "
                "Declara firmas, efectos transitivos, derechos y dependencias directas exactos. "
                "Los literales, read, add y less tienen una salida. Call devuelve las salidas de su contrato. "
                "Solo se permiten referencias a entradas y pasos anteriores. Aplica los permisos de la tarea.")
    return dict(model=model, seed=seed, temperature=0, max_output_tokens=MAX_OUTPUT_TOKENS,
                response_schema=schema(profile),
                messages=[dict(role="system", content=system), dict(role="user", content=task.prompt), *history])


def sample(task, profile, model, send, seed):
    history, replies = [], []
    failures = {}
    adapter_ns = 0
    artifact = None
    initial_valid = initial_correct = accepted = False
    repairs = 0
    for attempt in range(MAX_PROPOSALS):
        request = request_for(task, profile, model, history, seed)
        reply = send(task, profile, attempt, request)
        replies.append(reply)
        start = perf_counter_ns()
        result = construct(task.builder(), reply.text, profile)
        diagnosis = result.error
        if result.artifact is not None:
            diagnosis = functional(task, result.artifact)
        adapter_ns += perf_counter_ns() - start
        if attempt == 0:
            initial_valid = result.first is None
            initial_correct = initial_valid and diagnosis is None
        if result.first is not None:
            stage = result.first.stage
            failures[stage] = failures.get(stage, 0) + 1
        if diagnosis is not None and (result.first is None or diagnosis.stage != result.first.stage):
            stage = diagnosis.stage
            failures[stage] = failures.get(stage, 0) + 1
        repairs += len(result.repairs)
        if diagnosis is None:
            artifact = result.artifact
            accepted = True
            break
        # Supply the location and error class, and hold back experiment vectors.
        history.extend((
            dict(role="assistant", content=reply.text[:MAX_BYTES]),
            dict(role="user", content="Repara la propuesta manteniendo la tarea. Diagnóstico: "
                 + json.dumps(asdict(diagnosis), ensure_ascii=True, sort_keys=True)),
        ))

    def total(field):
        values = [getattr(reply, field) for reply in replies]
        return sum(values) if all(value is not None for value in values) else None

    return dict(task=task.key, profile=profile, seed=seed, initial_valid=initial_valid,
                initial_correct=initial_correct, accepted=accepted, proposals=len(replies),
                local_repairs=repairs, failures=failures, adapter_ns=adapter_ns,
                output_bytes=sum(len(reply.text.encode("utf-8")) for reply in replies),
                accepted_wire_bytes=len(artifact.wire(profile)) if artifact else None,
                canonical_region_bytes=len(artifact.wire()) if artifact else None,
                input_tokens=total("input_tokens"), output_tokens=total("output_tokens"),
                model_ms=total("model_ms"), cost_usd=total("cost_usd"))


def run(send, model="fixture-v1", seed=SEED):
    records = []
    for i, task in enumerate(tasks(seed)):
        order = PROFILES if i % 2 == 0 else PROFILES[::-1]
        for profile in order:
            records.append(sample(task, profile, model, send, seed + i))
    return records


def summarize(records):
    summaries = []
    for profile in PROFILES:
        group = [record for record in records if record["profile"] == profile]

        def total(field):
            values = [record[field] for record in group]
            return sum(values) if all(value is not None for value in values) else None

        summaries.append(dict(
            profile=profile, tasks=len(group), initial_valid=total("initial_valid"),
            initial_correct=total("initial_correct"), accepted=total("accepted"),
            proposals=total("proposals"), model_retries=total("proposals") - len(group),
            local_repairs=total("local_repairs"), output_bytes=total("output_bytes"),
            accepted_wire_bytes=total("accepted_wire_bytes"), canonical_region_bytes=total("canonical_region_bytes"),
            adapter_ns=total("adapter_ns"), input_tokens=total("input_tokens"),
            output_tokens=total("output_tokens"), model_ms=total("model_ms"), cost_usd=total("cost_usd"),
        ))
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", help="trusted executable accepting one JSON request on stdin")
    parser.add_argument("--model", help="same model identifier for both profiles")
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    if bool(args.provider) != bool(args.model):
        parser.error("--provider and --model are required together")
    if args.provider:
        def send(_task, _profile, _attempt, request):
            return external(args.provider, request)
    else:
        def send(task, profile, attempt, _request):
            return fixture(task, profile, attempt)

    model = args.model or "fixture-v1"
    print(json.dumps(dict(model=model, seed=args.seed, max_proposals=MAX_PROPOSALS,
                          max_output_tokens=MAX_OUTPUT_TOKENS, temperature=0), sort_keys=True))
    records = run(send, model, args.seed)
    for record in [*records, *summarize(records)]:
        print(json.dumps(record, sort_keys=True))


if __name__ == "__main__":
    main()
