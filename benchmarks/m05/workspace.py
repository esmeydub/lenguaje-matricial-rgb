"""Versioned region exchange with out-of-band identity and atomic activation."""
from dataclasses import dataclass
from hashlib import sha256
from threading import Lock
from types import MappingProxyType

from .contracts import Contract, EXPECTED, Rejected, check_link
from .native import check_behavior


@dataclass(frozen=True)
class Proposal:
    region: str
    base_version: int
    generation: int
    contract: Contract
    source: bytes


@dataclass(frozen=True)
class Submission:
    """Principal attached by the trusted host, outside the producer's payload."""
    principal: str
    proposal: Proposal


@dataclass(frozen=True)
class Installed:
    generation: int
    principal: str
    source_digest: str
    elf_digest: str
    contract: Contract
    elf: bytes


@dataclass(frozen=True)
class Release:
    version: int
    regions: MappingProxyType


class Workspace:
    def __init__(self, toolchain, editors, publishers):
        self._toolchain = toolchain
        self._editors = {actor: frozenset(scope) for actor, scope in editors.items()}
        self._publishers = frozenset(publishers)
        self._head = Release(0, MappingProxyType({}))
        self._lock = Lock()

    def read(self):
        with self._lock:
            return self._head

    def publish(self, publisher, submissions):
        with self._lock:
            if type(publisher) is not str or publisher not in self._publishers:
                raise Rejected("publish_authority")
            if not isinstance(submissions, tuple) or not 0 < len(submissions) <= len(EXPECTED):
                raise Rejected("invalid_batch")
            previous = self._head
            candidate = dict(previous.regions)
            targets = set()
            for submission in submissions:
                self._admit(previous, submission, targets)
                targets.add(submission.proposal.region)
            for submission in submissions:
                draft = submission.proposal
                elf = self._toolchain.compile(draft.region, draft.source)
                check_behavior(self._toolchain, draft.region, elf)
                candidate[draft.region] = Installed(
                    draft.generation + 1, submission.principal, sha256(draft.source).hexdigest(),
                    sha256(elf).hexdigest(), draft.contract, elf,
                )
            check_link({name: item.contract for name, item in candidate.items()})
            self._head = Release(previous.version + 1, MappingProxyType(candidate))
            return self._head

    def _admit(self, previous, submission, targets):
        if not isinstance(submission, Submission) or not isinstance(submission.proposal, Proposal):
            raise Rejected("invalid_submission")
        draft = submission.proposal
        key = draft.region
        if type(key) is not str or key not in EXPECTED:
            raise Rejected("unknown_region")
        if (type(submission.principal) is not str
                or key not in self._editors.get(submission.principal, ())):
            raise Rejected("edit_authority", key)
        if key in targets:
            raise Rejected("conflict", key)
        if type(draft.base_version) is not int or draft.base_version != previous.version:
            raise Rejected("stale_release", key)
        installed = previous.regions.get(key)
        generation = installed.generation if installed else 0
        if type(draft.generation) is not int or draft.generation != generation:
            raise Rejected("stale_region", key)
        if draft.contract != EXPECTED[key]:
            raise Rejected("contract_change", key)
        if installed and type(draft.source) is bytes and sha256(draft.source).hexdigest() == installed.source_digest:
            raise Rejected("unchanged_region", key)
