"""Tests of the entities, the action and the connection handling."""

import re
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    mock_restore_cache,
)

from custom_components.vcx_smartwc.const import DOMAIN
from custom_components.vcx_smartwc.diagnostics import async_get_config_entry_diagnostics
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.translation import async_get_translations

from .conftest import ADDRESS, FakeWC, status

PREFIX = "vcx_knob_1234"
CHINESE = re.compile(r"[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]")


async def setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def call(hass: HomeAssistant, domain: str, service: str, key: str, **data):
    await hass.services.async_call(
        domain,
        service,
        {"entity_id": f"{domain}.{PREFIX}_{key}", **data},
        blocking=True,
    )


async def test_states(hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry) -> None:
    await setup(hass, entry)

    def state(entity_id: str) -> str:
        return hass.states.get(entity_id).state

    assert state(f"binary_sensor.{PREFIX}_occupied") == "on"
    assert state(f"binary_sensor.{PREFIX}_connection") == "on"
    assert state(f"select.{PREFIX}_water_pressure") == "2"
    assert state(f"select.{PREFIX}_water_temperature") == "34"
    assert state(f"select.{PREFIX}_seat_temperature") == "37"
    assert state(f"select.{PREFIX}_dryer_temperature") == "45"
    assert state(f"sensor.{PREFIX}_dryer_output") == "40"


async def test_every_entity_is_named_in_both_languages(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    english = await async_get_translations(hass, "en", "entity", {DOMAIN})
    chinese = await async_get_translations(hass, "zh-Hans", "entity", {DOMAIN})
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert len(entities) == 26 + 3 + 5 + 16 + 20
    for item in entities:
        key = f"component.{DOMAIN}.entity.{item.domain}.{item.translation_key}.name"
        assert not CHINESE.search(english[key])
        assert CHINESE.search(chinese[key])
        assert not CHINESE.search(item.original_name)


async def test_chinese_home_assistant_shows_chinese(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry
) -> None:
    hass.config.language = "zh-Hans"
    await setup(hass, entry)
    names = {state.name for state in hass.states.async_all("button")}
    assert any(name.endswith("冲水") for name in names)


async def test_wc_that_never_answers(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry
) -> None:
    wc.silent = True
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get(f"binary_sensor.{PREFIX}_connection").state == "on"
    # No status entities that would stay unknown forever.
    assert hass.states.get(f"binary_sensor.{PREFIX}_occupied") is None
    queries = len(wc.writes)
    assert queries == 1
    await entry.runtime_data.async_refresh()
    assert len(wc.writes) == queries  # Does not keep asking.
    await call(hass, "button", "press", "flush")
    assert wc.commands == [b"\x07\x01\0\0"]
    # Should it start reporting after all, the status entities appear.
    wc.push(status(1, 0x02))
    await hass.async_block_till_done()
    assert hass.states.get(f"binary_sensor.{PREFIX}_occupied").state == "on"


@pytest.mark.parametrize("attribute", ["has_notify", "fail_notify"])
async def test_works_without_the_status_channel(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry, attribute: str
) -> None:
    setattr(wc, attribute, attribute == "fail_notify")
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    await call(hass, "button", "press", "stop")
    assert wc.commands == [b"\x09\x01\0\0"]


async def test_unconfirmed_buttons_are_disabled(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    registry = er.async_get(hass)
    for key in ("light_flush", "night_light", "pre_wet", "volume_up"):
        entity_id = registry.async_get_entity_id("button", DOMAIN, f"{ADDRESS}_{key}")
        assert registry.async_get(entity_id).disabled


async def test_commands_match_the_app(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry
) -> None:
    """Temperatures travel with each command as water, dryer, seat."""
    wc.silent = True
    await setup(hass, entry)
    assert wc.commands == []  # Setting up must never move or start anything.
    await call(hass, "select", "select_option", "seat_temperature", option="40")
    await call(hass, "select", "select_option", "dryer_temperature", option="50")
    await call(hass, "select", "select_option", "water_pressure", option="3")
    await call(hass, "button", "press", "rear_wash")
    await call(hass, "switch", "turn_on", "automatic_flush")
    await call(hass, "switch", "turn_off", "automatic_flush")
    assert wc.commands == [
        b"\x30\x01\0\x03",
        b"\x20\x01\x02\x03",
        b"\x21\x03\0\0",
        b"\x02\x01\x02\x03",
        b"\xc1\x01\x02\x03",
        b"\xc2\x01\x02\x03",
    ]
    assert hass.states.get(f"select.{PREFIX}_seat_temperature").state == "40"
    assert hass.states.get(f"select.{PREFIX}_water_temperature").state == "unknown"
    assert all(response for _, response in wc.writes)


async def test_reported_levels_are_sent_back_unchanged(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    await call(hass, "button", "press", "flush")
    assert wc.commands == [b"\x07\x01\x01\x02"]


async def test_last_values_survive_a_restart(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry
) -> None:
    wc.silent = True
    mock_restore_cache(
        hass,
        [
            State(f"select.{PREFIX}_seat_temperature", "37"),
            State(f"switch.{PREFIX}_automatic_flush", "on"),
        ],
    )
    await setup(hass, entry)
    assert hass.states.get(f"switch.{PREFIX}_automatic_flush").state == "on"
    await call(hass, "button", "press", "dry")
    assert wc.commands == [b"\x04\x01\0\x02"]


async def test_unconfirmed_write_is_used_if_nothing_else_is_offered(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry
) -> None:
    wc.properties = ["write-without-response"]
    await setup(hass, entry)
    await call(hass, "button", "press", "stop")
    assert not any(response for _, response in wc.writes)


async def test_silent_wc_is_left_alone_when_not_staying_connected(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry
) -> None:
    wc.silent = True
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options={"keep_connected": False})
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    connects = wc.connect_calls
    await entry.runtime_data.async_refresh()
    assert wc.connect_calls == connects
    assert not wc.is_connected
    assert entry.runtime_data.last_update_success
    await call(hass, "button", "press", "stop")
    assert wc.commands == [b"\x09\x01\0\0"]
    # The connection must be free again for the phone app after a command.
    await entry.runtime_data.async_refresh()
    assert not wc.is_connected
    wc.in_range = False
    await entry.runtime_data.async_refresh()
    assert not entry.runtime_data.last_update_success


async def test_pushed_changes_show_immediately(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    wc.push(status(1))
    await hass.async_block_till_done()
    assert hass.states.get(f"binary_sensor.{PREFIX}_occupied").state == "off"


async def test_reconnects_after_a_drop(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    wc.drop()
    await hass.async_block_till_done()
    assert hass.states.get(f"binary_sensor.{PREFIX}_connection").state == "off"
    await call(hass, "button", "press", "stop")
    assert wc.connect_calls == 2
    assert wc.commands == [b"\x09\x01\x01\x02"]


async def test_failed_command_is_reported(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    wc.fail_write = True
    with pytest.raises(HomeAssistantError):
        await call(hass, "button", "press", "stop")


@pytest.mark.parametrize(
    ("attribute", "value"),
    [
        ("in_range", False),
        ("fail_connect", True),
        ("has_service", False),
    ],
)
async def test_setup_retries_and_leaves_no_connection(
    hass: HomeAssistant,
    wc: FakeWC,
    entry: MockConfigEntry,
    attribute: str,
    value: bool,
) -> None:
    setattr(wc, attribute, value)
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert not wc.is_connected


async def test_unload_disconnects(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert not wc.is_connected


async def test_raw_command_action(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    data = {"config_entry_id": entry.entry_id, "command": "0A", "d1": 3}
    await hass.services.async_call(DOMAIN, "send_command", data, blocking=True)
    assert wc.commands == [b"\x0a\x03\0\0"]
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "send_command", data | {"config_entry_id": "x"}, blocking=True
        )
    for bad in ({"command": "100"}, {"command": "zz"}, {"d1": 256}):
        with pytest.raises(Exception, match=r"expected|value"):
            await hass.services.async_call(
                DOMAIN, "send_command", data | bad, blocking=True
            )
    assert len(wc.commands) == 1


async def test_diagnostics_hide_the_address(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["state"]["occupied"] is True
    assert ADDRESS not in str(result)


async def test_find_status(
    hass: HomeAssistant, wc: FakeWC, entry: MockConfigEntry
) -> None:
    wc.silent = True
    await setup(hass, entry)
    writes = len(wc.writes)

    async def remote_pressed(_duration: float) -> None:
        if wc.extra_notify is not None and len(wc.writes) > writes:
            wc.extra_notify(None, bytearray(b"\x12\x34"))
            wc.readable = b"\x02"

    with patch(
        "custom_components.vcx_smartwc.client.asyncio.sleep", side_effect=remote_pressed
    ):
        result = await hass.services.async_call(
            DOMAIN,
            "find_status",
            {"config_entry_id": entry.entry_id, "duration": 10},
            blocking=True,
            return_response=True,
        )
    assert result["status_channel"] == "listening"
    assert [(item["channel"], item["data"]) for item in result["received"]] == [
        ("ff02", "12 34")
    ]
    assert result["changed"] == ["ff02"]
    assert "ffa0/ffa1: write" in result["channels"]
    assert ADDRESS not in str(result)
    # Nothing but the harmless status request may be sent.
    assert wc.commands == []
    assert wc.extra_notify is None
