"""Tests of the setup and options dialogs."""

from unittest.mock import patch

from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.vcx_toilet.const import DOMAIN
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
from homeassistant.config_entries import SOURCE_BLUETOOTH, SOURCE_USER
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from .conftest import ADDRESS, NAME, FakeToilet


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


async def test_discovery(hass: HomeAssistant, toilet: FakeToilet) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_BLUETOOTH}, data=service_info()
    )
    assert result["step_id"] == "confirm"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"pair": False}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_ADDRESS: ADDRESS}
    assert toilet.pair_calls == 0
    await hass.async_block_till_done()


async def test_manual_with_failed_first_try(
    hass: HomeAssistant, toilet: FakeToilet
) -> None:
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
    toilet.fail_connect = True
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"pair": True}
    )
    assert result["errors"] == {"base": "cannot_connect"}
    toilet.fail_connect = False
    toilet.fail_pair = True  # Some units refuse pairing but still work.
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"pair": True}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"] == {"pair": True}
    await hass.async_block_till_done()
    assert toilet.pair_calls >= 1


async def test_nothing_found(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["reason"] == "no_devices_found"


async def test_options(
    hass: HomeAssistant, toilet: FakeToilet, entry: MockConfigEntry
) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert toilet.is_connected
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"keep_connected": False, "poll_interval": 60, "pair": False},
    )
    await hass.async_block_till_done()
    assert entry.runtime_data.update_interval.total_seconds() == 60
    # Connects for each check only, which leaves the toilet free for a phone.
    assert not toilet.is_connected
    assert hass.states.get("binary_sensor.vcx_knob_1234_connection").state == "on"
