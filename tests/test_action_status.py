"""A command the vehicle rejects is reported as a failure, not success."""

import asyncio
from unittest.mock import AsyncMock, MagicMock

from homeassistant.exceptions import HomeAssistantError
from hyundai_kia_connect_api.const import ORDER_STATUS
import pytest

from custom_components.kia_uvo.coordinator import HyundaiKiaConnectDataUpdateCoordinator


def _coordinator(status: ORDER_STATUS | None) -> MagicMock:
    coordinator = MagicMock()
    coordinator._action_lock = asyncio.Lock()
    coordinator.async_check_and_refresh_token = AsyncMock()

    async def run(fn, *args):
        return fn(*args)

    coordinator.hass.async_add_executor_job = AsyncMock(side_effect=run)
    coordinator.async_await_action_and_refresh = AsyncMock(return_value=status)
    coordinator._raise_if_action_failed = (
        HyundaiKiaConnectDataUpdateCoordinator._raise_if_action_failed
    )
    return coordinator


async def _send(coordinator: MagicMock) -> None:
    await HyundaiKiaConnectDataUpdateCoordinator._async_send_action(
        coordinator, "v1", lambda: "TX-1", "start climate"
    )


async def test_failed_action_raises() -> None:
    coordinator = _coordinator(ORDER_STATUS.FAILED)
    with pytest.raises(HomeAssistantError, match="rejected 'start climate'"):
        await _send(coordinator)
    coordinator.async_await_action_and_refresh.assert_awaited_once_with("v1", "TX-1")


@pytest.mark.parametrize(
    "status",
    [ORDER_STATUS.SUCCESS, ORDER_STATUS.PENDING, ORDER_STATUS.TIMEOUT, None],
)
async def test_other_statuses_do_not_raise(status: ORDER_STATUS | None) -> None:
    await _send(_coordinator(status))


async def test_polling_error_does_not_raise() -> None:
    coordinator = _coordinator(None)
    coordinator.async_await_action_and_refresh.side_effect = RuntimeError("boom")
    await _send(coordinator)
