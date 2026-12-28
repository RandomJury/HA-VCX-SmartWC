"""Tests of the setup and options dialogs."""

from unittest.mock import patch

from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.vcx_smartwc.const import DOMAIN
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
from homeassistant.config_entries import SOURCE_BLUETOOTH, SOURCE_USER, ConfigEntryState
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from .conftest import ADDRESS, NAME, FakeWC


def service_info(name: str = NAME, address: str = ADDRESS) -> BluetoothServiceInfoBleak:
    return BluetoothServiceInfoBleak(
        name=name,
        address=address,
        rssi=-60,
        manufacturer_data={},
        service_data={},
        service_uuids=[],
        source="local",
        device=BLEDevice(address, name, {}),
        advertisement=AdvertisementData(name, {}, {}, [], None, -60, ()),
        connectable=True,
        time=0,
        tx_power=None,
    )


async def start(hass: HomeAssistant):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_BLUETOOTH}, data=service_info()
    )
    assert result["step_id"] == "confirm"
    return result


async def test_wc_that_never_answers_can_be_added(
    hass: HomeAssistant, wc: FakeWC
) -> None:
    """Most WCs that use the DM Toilet Control app behave like this."""
    wc.silent = True
    result = await start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_ADDRESS: ADDRESS}
    await hass.async_block_till_done()
    assert result["result"].state is ConfigEntryState.LOADED
    assert wc.pair_calls == 0
    assert wc.commands == []


@pytest.mark.parametrize(
    ("attribute", "value", "error", "details"),
    [
        ("in_range", False, "not_in_range", "range"),
        ("fail_connect", True, "cannot_connect", "no slot"),
        ("has_service", False, "unsupported", "ff00"),
    ],
)
async def test_errors_say_what_went_wrong(
    hass: HomeAssistant,
    wc: FakeWC,
    attribute: str,
    value: bool,
    error: str,
    details: str,
) -> None:
    result = await start(hass)
    original = getattr(wc, attribute)
    setattr(wc, attribute, value)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["errors"] == {"base": error}
    assert details in result["description_placeholders"]["details"]
    assert not wc.is_connected
    setattr(wc, attribute, original)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()


async def test_manual(hass: HomeAssistant, wc: FakeWC) -> None:
    with patch(
        "homeassistant.components.bluetooth.async_discovered_service_info",
        return_value=[service_info(), service_info("Other", "11:22:33:44:55:66")],
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
    choices = result["data_schema"].schema[CONF_ADDRESS].container
    assert list(choices) == [ADDRESS]
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS: ADDRESS}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()


async def test_nothing_found(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["reason"] == "no_devices_found"


async def test_options(hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert wc.is_connected
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"keep_connected": False, "poll_interval": 60, "pair": False},
    )
    await hass.async_block_till_done()
    assert entry.runtime_data.update_interval.total_seconds() == 60
    # Connects for each check only, which leaves the WC free for a phone.
    assert not wc.is_connected
    assert hass.states.get("binary_sensor.vcx_knob_1234_connection").state == "on"
