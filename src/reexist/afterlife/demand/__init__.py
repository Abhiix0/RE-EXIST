"""AFTERLIFE surviving demand intelligence package."""

from reexist.afterlife.demand.community import analyze_community_demand
from reexist.afterlife.demand.deduplicator import deduplicate_demand_observations
from reexist.afterlife.demand.models import (
    DemandAssessment,
    DemandObservation,
    DemandSignalKind,
    DemandStatus,
)
from reexist.afterlife.demand.service import (
    SurvivingDemandService,
    WebResearchDemandProvider,
)

__all__ = [
    "DemandAssessment",
    "DemandObservation",
    "DemandSignalKind",
    "DemandStatus",
    "SurvivingDemandService",
    "WebResearchDemandProvider",
    "analyze_community_demand",
    "deduplicate_demand_observations",
]
