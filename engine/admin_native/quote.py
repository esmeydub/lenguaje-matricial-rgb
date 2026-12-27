"""Apply an audited native discount after the existing F12 quote is authorized."""
from dataclasses import replace
from pathlib import Path
from struct import Struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine/admin_f16"))
from package import load
from state import ENTRY

INPUT = Struct("<III")
OUTPUT = Struct("<II")
FUEL = 20


class NativeQuoteSystem:
    def __init__(self, original, executable):
        self.original = original
        self.catalog = original.catalog
        self.executable = Path(executable).resolve()

    def read(self):
        return self.original.read()

    def run(self, entry, args, grants, fuel):
        outcome = self.original.run(entry, args, grants, fuel)
        if entry != ENTRY or outcome.error:
            return outcome
        subtotal, = outcome.values
        try:
            result = subprocess.run([self.executable], input=INPUT.pack(subtotal, 0, FUEL),
                                    cwd=self.executable.parent, env={}, capture_output=True, timeout=3)
        except (OSError, subprocess.SubprocessError):
            return replace(outcome, values=(), error="native_quote")
        if result.returncode != 0 or len(result.stdout) != OUTPUT.size or result.stderr:
            return replace(outcome, values=(), error="native_quote")
        total, status = OUTPUT.unpack(result.stdout)
        if status or total > subtotal:
            return replace(outcome, values=(), error="native_quote")
        return replace(outcome, values=(total,))


def load_native_orders(bundle, executable):
    package = load(bundle)
    return replace(package, ui=replace(package.ui, system=NativeQuoteSystem(package.ui.system, executable)))
