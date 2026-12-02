"""Fixtures for the Home Assistant based tests (run in CI)."""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations in every test."""
    return


@pytest.fixture(autouse=True)
def calls_waited_for_long(monkeypatch):
    """No time limit on the service calls by default.

    ``async_fire_time_changed`` runs every timer of the event loop due by the time
    fired, the time limit of a call still being answered too: a test that moves
    the clock an hour on would end such a call as not answered, which never
    happens in Home Assistant (its clock does not jump). The tests of the limit
    set their own.
    """
    from custom_components.advanced_climate import util

    monkeypatch.setattr(util, "CALL_TIMEOUT_SECONDS", 24 * 3600.0)
