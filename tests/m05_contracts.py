"""Exercise the two independently authored RGB regions and the M05 broker."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from random import Random
import struct
import sys
from threading import Barrier
from zlib import crc32

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks" / "m04_practica"))

from m05.contracts import MAX_U24, PACK, RATE, Port, Rejected, check_link
from m05.dispatch import EDITORS, PUBLISHER, QUOTE_GRANTS, initial_submissions, quote
from m05.native import NativeToolchain
from m05.workspace import Proposal, Submission, Workspace
from rgb import Cell, assemble


def moved_matrix(source):
    """A valid alternate representation of the same row-major code."""
    draft = bytearray(source[:-4])
    width, height = struct.unpack_from("<II", draft, 24)
    struct.pack_into("<II", draft, 24, 1, width * height)
    struct.pack_into("<QQ", draft, 44, 1, width * height)
    return bytes(draft) + struct.pack("<I", crc32(draft))


def functional(toolchain, release):
    rng = Random(5017)
    cases = {
        (units, capacity, rate)
        for units in (0, 1, 23, 24, 25, 959, 960, 961, MAX_U24)
        for capacity in (1, 24, 65535)
        for rate in (0, 125, 65535)
    }
    cases.update((rng.randrange(MAX_U24 + 1), rng.randrange(1, 65536), rng.randrange(65536))
                 for _ in range(96))
    error_count = 0
    for units, capacity, rate in sorted(cases):
        boxes = -(-units // capacity)
        pallets = -(-boxes // 40)
        total = boxes * rate + pallets * 250
        try:
            actual = quote(toolchain, release, units, capacity, rate, QUOTE_GRANTS)
        except Rejected as error:
            assert total > MAX_U24 and error.code == "arithmetic" and error.region == "tarifa", error
            error_count += 1
        else:
            assert total <= MAX_U24 and actual == {
                "unidades": units, "capacidad": capacity, "cajas": boxes,
                "centavos_por_caja": rate, "total_centavos": total,
            }, (units, capacity, rate, actual)
    assert quote(toolchain, release, 1000, 24, 125, QUOTE_GRANTS)["total_centavos"] == 5750
    print(f"M05_REFERENCE: PASS cases={len(cases)} overflow={error_count}")


def check_publication(toolchain):
    pack, tariff = initial_submissions()
    workspace = Workspace(toolchain, EDITORS, (PUBLISHER,))
    count = 0

    def reject_without_change(code, action):
        nonlocal count
        before = workspace.read()
        try:
            action()
        except Rejected as error:
            assert error.code == code, (code, error)
        else:
            raise AssertionError(f"se aceptó {code}")
        assert workspace.read() is before
        count += 1

    reject_without_change("publish_authority", lambda: workspace.publish(pack.principal, (pack, tariff)))
    reject_without_change("edit_authority", lambda: workspace.publish(PUBLISHER, (
        replace(pack, principal=tariff.principal), tariff,
    )))
    reject_without_change("edit_authority", lambda: workspace.publish(PUBLISHER, (
        pack, replace(tariff, principal="desconocido"),
    )))
    reject_without_change("conflict", lambda: workspace.publish(PUBLISHER, (
        pack, replace(pack, proposal=replace(pack.proposal, source=moved_matrix(pack.proposal.source))),
    )))
    reject_without_change("contract_change", lambda: workspace.publish(PUBLISHER, (
        pack, replace(tariff, proposal=replace(tariff.proposal, contract=replace(
            RATE, effects=RATE.effects + ("filesystem",),
        ))),
    )))
    reject_without_change("contract_change", lambda: workspace.publish(PUBLISHER, (
        replace(pack, proposal=replace(pack.proposal, contract=replace(PACK, output=Port("unidades")))), tariff,
    )))
    reject_without_change("incomplete_release", lambda: workspace.publish(PUBLISHER, (pack,)))
    reject_without_change("incompatible_link", lambda: check_link({
        "embalaje": PACK, "tarifa": replace(RATE, inputs=(Port("kilogramos"), RATE.inputs[1])),
    }))
    corrupted = tariff.proposal.source[:-1] + bytes([tariff.proposal.source[-1] ^ 1])
    reject_without_change("compiler_rejected", lambda: workspace.publish(PUBLISHER, (
        pack, replace(tariff, proposal=replace(tariff.proposal, source=corrupted)),
    )))
    valid_wrong = assemble((
        Cell("header", "header", (2,)), Cell("boxes", "input", (0,)),
        Cell("rate", "input", (1,)), Cell("out", "return", ("boxes",)),
    ))
    reject_without_change("behavior", lambda: workspace.publish(PUBLISHER, (
        pack, replace(tariff, proposal=replace(tariff.proposal, source=valid_wrong)),
    )))
    assert workspace.read().version == 0 and not workspace.read().regions

    release = workspace.publish(PUBLISHER, (pack, tariff))
    assert release.version == 1 and workspace.read() is release
    for name, submission in (("embalaje", pack), ("tarifa", tariff)):
        item = release.regions[name]
        assert item.principal == submission.principal and item.generation == 1
        assert item.source_digest == sha256(submission.proposal.source).hexdigest()
        assert item.elf_digest == sha256(item.elf).hexdigest()

    reject_without_change("stale_release", lambda: workspace.publish(PUBLISHER, (pack,)))
    reject_without_change("stale_region", lambda: workspace.publish(PUBLISHER, (
        replace(pack, proposal=replace(pack.proposal, base_version=1)),
    )))
    reject_without_change("unchanged_region", lambda: workspace.publish(PUBLISHER, (
        replace(pack, proposal=replace(pack.proposal, base_version=1, generation=1)),
    )))

    class NeverInvoke:
        def invoke(self, *args):
            raise AssertionError("no se debe iniciar ningún binario")

    reject_without_change("invoke_authority", lambda: quote(NeverInvoke(), release, 1000, 24, 125,
                                                           frozenset(("embalaje",))))
    for units, capacity, rate in ((1000, 0, 125), (1000, 65536, 125), (True, 24, 125),
                                  (MAX_U24 + 1, 24, 125), (1000, 24, 65536)):
        reject_without_change("input_range", lambda: quote(NeverInvoke(), release, units, capacity, rate,
                                                           QUOTE_GRANTS))

    ready = Barrier(2)

    def writer(submission):
        draft = submission.proposal
        updated = Submission(submission.principal, Proposal(
            draft.region, 1, 1, draft.contract, moved_matrix(draft.source),
        ))
        ready.wait(timeout=5)
        try:
            return workspace.publish(PUBLISHER, (updated,)).version
        except Rejected as error:
            return error.code

    with ThreadPoolExecutor(max_workers=2) as executor:
        winners = list(executor.map(writer, (pack, tariff)))
    assert winners.count(2) == winners.count("stale_release") == 1
    assert workspace.read().version == 2 and release.version == 1
    assert sorted(entry.generation for entry in workspace.read().regions.values()) == [1, 2]
    assert quote(toolchain, workspace.read(), 1000, 24, 125, QUOTE_GRANTS) == quote(
        toolchain, release, 1000, 24, 125, QUOTE_GRANTS,
    )
    print(f"M05_COLLABORATION: PASS rejected={count} writers=2 successful_concurrent_updates=1")
    return release


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler")
    native = NativeToolchain(parser.parse_args().compiler)
    stable = check_publication(native)
    functional(native, stable)
