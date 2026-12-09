"""Evidence contracts ensuring source traceability and epistemic clarity.

Status: Provisional foundation contracts (Phase 00).
"""

from datetime import UTC, datetime

from pydantic import AnyUrl, AwareDatetime, BaseModel, ConfigDict, Field

from reexist.models.enums import ClaimEpistemicStatus, EvidenceReliability, SourceType


def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class ReexistBaseModel(BaseModel):
    """Base model enforcing strict field validation across shared contracts."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


class EvidenceReference(ReexistBaseModel):
    """Lightweight, traceable pointer to an EvidenceRecord."""

    evidence_id: str = Field(min_length=1, max_length=128)
    source_url: AnyUrl
    source_type: SourceType
    relevance_note: str | None = Field(default=None, max_length=500)


class EvidenceRecord(ReexistBaseModel):
    """Full evidence record linking a claim to its original source and extract."""

    evidence_id: str = Field(min_length=1, max_length=128)
    investigation_id: str = Field(min_length=1, max_length=128)
    source_url: AnyUrl
    source_type: SourceType
    retrieved_at: AwareDatetime = Field(default_factory=utc_now)
    published_at: AwareDatetime | None = Field(default=None)
    claim: str = Field(min_length=1, max_length=2000)
    extract: str = Field(min_length=1, max_length=5000)
    epistemic_status: ClaimEpistemicStatus = ClaimEpistemicStatus.VERIFIED_OBSERVATION
    reliability: EvidenceReliability = EvidenceReliability.UNKNOWN
    notes: str | None = Field(default=None, max_length=1000)

    def to_reference(self, relevance_note: str | None = None) -> EvidenceReference:
        """Create an EvidenceReference pointing to this record."""
        return EvidenceReference(
            evidence_id=self.evidence_id,
            source_url=self.source_url,
            source_type=self.source_type,
            relevance_note=relevance_note,
        )

