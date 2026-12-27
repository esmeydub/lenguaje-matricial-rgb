"""Trusted host operations over the published F12 catalog."""
from dataclasses import replace

from m02.model import Datum, Definition, ensure
from m03.store import Store
from m03.transform import Patch


class System:
    def __init__(self, catalog):
        self.catalog = catalog
        self._store = Store(catalog.entries)

    def read(self):
        return self._store.read()

    def run(self, entry, args, grants, fuel):
        ensure(entry in self.catalog.exports, "private_entry", entry)
        return self.read().run(entry, args, grants, fuel)

    def update_resource(self, base, target, value, editable):
        ensure(base is self.read(), "stale_version")
        key = target.id
        old = base.regions.get(key)
        ensure(isinstance(old, Datum), "resource_target", key)
        return self._store.commit(Patch(base.version, target, replace(old, value=value)), editable)

    def update_component(self, base, target, candidate, editable):
        ensure(base is self.read(), "stale_version")
        key = target.id
        ensure(candidate.catalog.modules == self.catalog.modules, "module_contract_change", key)
        proposed = candidate.read()
        ensure(proposed.regions.keys() == base.regions.keys() and
               all(entry == proposed.regions[k] for k, entry in base.regions.items() if k != key),
               "component_scope_change", key)
        entry = proposed.regions.get(key)
        ensure(isinstance(entry, Definition) and isinstance(base.regions.get(key), Definition),
               "component_target", key)
        refs = tuple(base.token(k) for k in sorted(entry.contract.dependencies))
        return self._store.commit(Patch(base.version, target, entry, refs), editable)
