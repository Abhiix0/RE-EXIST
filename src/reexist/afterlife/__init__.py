"""AFTERLIFE foundation module.

Discovers potentially dormant open-source software, classifies dormancy,
investigates historical context and surviving demand, performs read-only
technical archaeology, assesses license eligibility, and plans recovery.

Owner: Abhi.
"""

from reexist.afterlife.investigation import AfterlifePipeline
from reexist.afterlife.tools import AfterlifeToolset

__all__ = ["AfterlifePipeline", "AfterlifeToolset"]
