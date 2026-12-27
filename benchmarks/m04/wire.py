"""Canonical encoding of validated regions and equivalent numeric SSA."""
from m02.model import Add, Call, Datum, Less, Literal, Read

from .schema import PROFILES, REGIONAL, fail


def path(key):
    return "/".join(key)


def to_wire(regions, entry, profile):
    if profile not in PROFILES:
        fail("profile", field="profile")
    regional = profile == REGIONAL

    def ports(ref):
        if not regional:
            return [ref.step, ref.index]
        if ref.step is None:
            return {"arg": ref.index}
        return {"node": f"n{ref.step}", "out": ref.index}

    def rights(values):
        return [{"right": right.right.value, "region": path(right.region)}
                for right in sorted(values, key=lambda p: (p.right.value, p.region))]

    def interface(obj):
        return dict(inputs=[kind.value for kind in obj.inputs], outputs=[kind.value for kind in obj.outputs],
                    reads=[path(key) for key in sorted(obj.reads)], permissions=rights(obj.permissions),
                    budget=obj.budget, dependencies=[path(key) for key in sorted(obj.dependencies)])

    def instruction(step, index):
        if isinstance(step, Literal):
            fields = dict(op="literal", type=step.type.value, value=step.value)
        elif isinstance(step, (Add, Less)):
            fields = dict(op="add" if isinstance(step, Add) else "less",
                          left=ports(step.left), right=ports(step.right))
        elif isinstance(step, Read):
            fields = dict(op="read", region=path(step.region))
        else:
            assert isinstance(step, Call)
            fields = dict(op="call", region=path(step.region), args=list(map(ports, step.args)),
                          delegate=rights(step.delegate))
        if regional:
            fields["id"] = f"n{index}"
        return fields

    directory = []
    for region in sorted(regions, key=lambda item: item.id):
        if isinstance(region, Datum):
            directory.append(dict(kind="data", id=path(region.id), type=region.type.value, value=region.value))
        else:
            directory.append(dict(kind="definition", id=path(region.id), contract=interface(region.contract),
                                  steps=[instruction(step, i) for i, step in enumerate(region.steps)],
                                  outputs=list(map(ports, region.outputs))))
    return dict(profile=profile, entry=path(entry), regions=directory)
