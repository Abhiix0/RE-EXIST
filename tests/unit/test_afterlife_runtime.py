"""Lifecycle regressions for investigation resource composition."""

import asyncio

import httpx
import pytest

from reexist.afterlife.investigation import open_investigation_pipeline
from reexist.intelligence.depsdev import DepsDevConfig
from reexist.intelligence.osv import OSVConfig
from reexist.intelligence.pypi import PyPIConfig
from reexist.models import InvestigationMode, InvestigationRequest


@pytest.mark.parametrize("exit_mode", ["success", "exception", "cancel", "initialization"])
async def test_runtime_closes_opened_transports(exit_mode: str) -> None:
    opened: list[str] = []
    closed: list[str] = []

    class Transport(httpx.MockTransport):
        def __init__(self, provider: str) -> None:
            super().__init__(lambda request: httpx.Response(200))
            self.provider = provider

        async def aclose(self) -> None:
            closed.append(self.provider)

    def transport_factory(provider: str) -> Transport:
        if exit_mode == "initialization" and provider == "osv":
            raise RuntimeError("transport unavailable")
        opened.append(provider)
        return Transport(provider)

    async def run() -> None:
        request = InvestigationRequest(mode=InvestigationMode.AFTERLIFE, objective="Assess example")
        async with open_investigation_pipeline(
            request,
            pypi=PyPIConfig(),
            osv=OSVConfig(),
            depsdev=DepsDevConfig(),
            transport_factory=transport_factory,
        ):
            if exit_mode == "cancel":
                task = asyncio.current_task()
                assert task is not None
                task.cancel()
                await asyncio.sleep(0)
            if exit_mode == "exception":
                raise RuntimeError("investigation failed")

    if exit_mode == "success":
        await run()
    else:
        expected = asyncio.CancelledError if exit_mode == "cancel" else RuntimeError
        with pytest.raises(expected):
            await asyncio.create_task(run())

    assert opened == (
        ["github", "pypi"]
        if exit_mode == "initialization"
        else ["github", "pypi", "osv", "depsdev"]
    )
    assert closed == list(reversed(opened))
