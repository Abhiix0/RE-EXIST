"""Normalized repository dependency inventory for AFTERLIFE."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import Field

from reexist.afterlife.archaeology import ParsedManifest
from reexist.intelligence.pypi import normalize_pypi_name
from reexist.models import ReexistBaseModel

_DEP_SPEC_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]+\])?\s*(.*)$")
_EXACT_PIN_RE = re.compile(r"==\s*([0-9][A-Za-z0-9.!+_-]*)")


class DependencyEntry(ReexistBaseModel):
    """Normalized dependency declaration extracted from repository manifests."""

    name: str = Field(min_length=1)
    normalized_name: str = Field(min_length=1)
    version_spec: str | None = Field(default=None)
    resolved_version: str | None = Field(default=None)
    version_source: Literal["declared_pin", "lockfile"] | None = None
    source_file: str = Field(min_length=1)
    scope: Literal["runtime", "dev", "optional"] = "runtime"
    is_dynamic_unresolved: bool = Field(default=False)


class DependencyInventory(ReexistBaseModel):
    """Complete normalized dependency inventory across inspected manifests."""

    entries: list[DependencyEntry] = Field(default_factory=list)
    has_dynamic_manifests: bool = Field(default=False)
    unresolved_sources: list[str] = Field(default_factory=list)


def _split_requirement(raw_req: str) -> tuple[str, str | None]:
    cleaned = raw_req.split(";", 1)[0].strip()
    if match := _DEP_SPEC_RE.match(cleaned):
        name = match.group(1)
        spec = match.group(2).strip() or None
        return name, spec
    return cleaned, None


def build_dependency_inventory(manifests: list[ParsedManifest]) -> DependencyInventory:
    """Normalize dependencies from parsed manifests without inventing resolved versions."""
    resolved_map: dict[str, str] = {}
    has_dynamic = False
    unresolved_sources: list[str] = []

    for manifest in manifests:
        if manifest.is_dynamic_incomplete:
            has_dynamic = True
            unresolved_sources.append(manifest.file_path)
        for pkg_name, ver in manifest.resolved_packages.items():
            try:
                norm = normalize_pypi_name(pkg_name)
            except ValueError:
                norm = pkg_name.lower()
            resolved_map[norm] = ver

    entries: list[DependencyEntry] = []
    seen_keys: set[tuple[str, str, str]] = set()

    for manifest in manifests:
        for scope, raw_list in [
            ("runtime", manifest.dependencies),
            ("dev", manifest.dev_dependencies),
        ]:
            for raw_req in raw_list:
                raw_name, spec = _split_requirement(raw_req)
                try:
                    norm = normalize_pypi_name(raw_name)
                except ValueError:
                    norm = raw_name.lower()

                key = (norm, scope, manifest.file_path)
                if key in seen_keys:
                    continue
                seen_keys.add(key)

                # Only attach resolved_version if present in a parsed lockfile or exact == pin.
                resolved = resolved_map.get(norm)
                version_source: Literal["declared_pin", "lockfile"] | None = None
                if resolved is not None:
                    version_source = "lockfile"
                elif spec and (pin := _EXACT_PIN_RE.fullmatch(spec)):
                    resolved = pin.group(1)
                    version_source = "declared_pin"

                entries.append(
                    DependencyEntry(
                        name=raw_name,
                        normalized_name=norm,
                        version_spec=spec,
                        resolved_version=resolved,
                        version_source=version_source,
                        source_file=manifest.file_path,
                        scope=scope,  # type: ignore[arg-type]
                        is_dynamic_unresolved=manifest.is_dynamic_incomplete and resolved is None,
                    )
                )

    return DependencyInventory(
        entries=entries,
        has_dynamic_manifests=has_dynamic,
        unresolved_sources=unresolved_sources,
    )
