"""Exercise the public Python SDK and CLI from outside the source directory."""
import argparse
import json
import os
from pathlib import Path
from struct import pack
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sdk"))
from mrg_sdk import Client, MRGError, VERSION, identify, read_reduction, read_u32, read_vector, write_u32

EXAMPLES = ROOT / "examples"
ELF = EXAMPLES / "mrg_h4e/despacho.mrg"
GPU = EXAMPLES / "mrg_gpu"
CATALOG = EXAMPLES / "mrg_component_collaboration/fusionado.json"
UI = EXAMPLES / "mrg_ui/cotizador.mrg"
ADMIN = EXAMPLES / "mrg_admin/sistema.mrg"
META = ROOT / "release" / VERSION / "release.json"
GRANTS = ("invoke:pedidos/total", "invoke:tarifas/cotizar", "read:tarifas/recargo")


def rejected(fn, error=ValueError):
    try:
        fn()
    except error:
        return
    raise AssertionError("expected rejection")


def invoke(cwd, *args):
    return subprocess.run([ROOT / "sdk/mrg", *args], cwd=cwd, capture_output=True, text=True, timeout=180)


def profiles():
    files = (ELF, GPU / "suma_vectores.mrg", GPU / "reducir_suma.mrg",
             GPU / "multiplicar_matrices.mrg", CATALOG, UI, ADMIN)
    release = json.loads(META.read_text())
    assert release["version"] == VERSION
    assert release["profiles"] == [identify(file)["profile"] for file in files]
    assert all(identify(file)["bytes"] == file.stat().st_size for file in files)


def codecs(work):
    words = work / "words.u32"
    write_u32(words, [0, 1, 0xffffffff])
    assert words.read_bytes() == pack("<III", 0, 1, 0xffffffff)
    assert read_u32(words) == (0, 1, 0xffffffff)
    rejected(lambda: write_u32(words, [3]), FileExistsError)
    rejected(lambda: write_u32(work / "new", [True]))
    rejected(lambda: write_u32(work / "new", [-1]))
    assert not (work / "new").exists()
    short = work / "short.bin"
    short.write_bytes(b"\x01")
    for reader in (read_u32, read_vector, read_reduction, identify):
        rejected(lambda: reader(short))
    fifo = work / "input.fifo"
    os.mkfifo(fifo)
    rejected(lambda: identify(fifo))


def numeric(client, work, backend):
    left, right = work / "a.u32", work / "b.u32"
    write_u32(left, [10, 0xffffff, 0x1000000])
    write_u32(right, [20, 1, 0])
    out = work / "vector.bin"
    result = client.run_data(GPU / "suma_vectores.mrg", [left, right], out, backend=backend)
    assert result["backend"] == backend or backend == "auto" and result["backend"] == "cpu"
    assert read_vector(out) == ((30, 0), (0, 1), (0, 3))
    total = work / "total.bin"
    client.run_data(GPU / "reducir_suma.mrg", [left], total, backend=backend)
    assert read_reduction(total) == (0, 3)
    rejected(lambda: client.run_data(GPU / "reducir_suma.mrg", [left, right], work / "bad"))
    rejected(lambda: client.run_data(GPU / "suma_vectores.mrg", [left, right], out, backend=backend), MRGError)
    a, b, product = work / "ma.u32", work / "mb.u32", work / "product.u32"
    write_u32(a, [1, 2, 3, 4, 5, 6])
    write_u32(b, [7, 8, 9, 10, 11, 12])
    client.run_data(GPU / "multiplicar_matrices.mrg", [a, b], product, shape=(2, 3, 2), backend=backend)
    assert read_u32(product) == (58, 64, 139, 154)
    rejected(lambda: client.run_data(GPU / "multiplicar_matrices.mrg", [a, b], work / "bad", shape=(2, 0, 2)))


def local(client, work):
    profiles()
    codecs(work)
    result = invoke(work, "--version")
    assert result.returncode == 0 and result.stdout.strip() == VERSION
    result = invoke(work, "inspect", UI)
    assert json.loads(result.stdout)["validation"] == "header"
    native = invoke(work, "eval", ELF, "264", "24")
    assert native.returncode == 0 and json.loads(native.stdout) == {"value": 13, "status": 0}, native.stderr
    rejected(lambda: client.compile(UI, work / "invalid.elf"))
    assert client.plan(GPU / "suma_vectores.mrg", length=3)["backend"] == "cpu"
    rejected(lambda: client.plan(GPU / "suma_vectores.mrg", length=3, shape=(2, 2, 2)))
    numeric(client, work, "auto")
    assert "pedidos/total" in client.inspect_catalog(CATALOG)["exports"]
    assert client.run_component(CATALOG, "pedidos/total", [100, 200], grants=GRANTS, fuel=20)["values"] == [339]
    rejected(lambda: client.run_component(CATALOG, "pedidos/total", [100, 200], grants=(), fuel=20), MRGError)
    folder = EXAMPLES / "mrg_component_authoring/extra"
    task = folder / "task.json"
    assert client.author_schema(task)["additionalProperties"] is False
    proposal = (folder / "structured.json").read_text()
    rewritten = client.build_component(task, EXAMPLES / "mrg_components/cotizador.json", proposal)
    result = work / "authored.json"
    result.write_text(json.dumps(rewritten))
    assert "pedidos/total_extra" in client.inspect_catalog(result)["exports"]
    rejected(lambda: client.open_window(ADMIN))
    rejected(lambda: client.open_window(UI, database=work / "unused"))
    with patch("mrg_sdk.client._invoke") as call:
        client.open_window(UI)
        assert call.call_args.args[0][0] == ROOT / "engine/ui_demo/mrg-ui"
        client.open_window(ADMIN, database=work / "orders.sqlite")
        assert call.call_args.args[0][-2:] == ["--db", work / "orders.sqlite"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", choices=("software", "integrated", "discrete"))
    args = parser.parse_args()
    with TemporaryDirectory(prefix="mrg-sdk-f18-") as folder:
        work = Path(folder)
        client = Client()
        if args.backend:
            numeric(client, work, args.backend)
            print(f"MRG_SDK_GPU: PASS backend={args.backend} profiles=3")
        else:
            local(client, work)
            print("MRG_SDK: PASS profiles=7 cli_external_cwd=1 authoring=1")
