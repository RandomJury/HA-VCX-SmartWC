"""Tests of the entities, the action and the connection handling."""

import re

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.vcx_toilet.const import DOMAIN
from custom_components.vcx_toilet.diagnostics import async_get_config_entry_diagnostics
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.translation import async_get_translations

from .conftest import ADDRESS, FakeToilet, status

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


async def test_states(
    hass: HomeAssistant, toilet: FakeToilet, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)

    def state(entity_id: str) -> str:
        return hass.states.get(entity_id).state

    assert state(f"binary_sensor.{PREFIX}_occupied") == "on"
    assert state(f"binary_sensor.{PREFIX}_connection") == "on"
    assert state(f"switch.{PREFIX}_night_light") == "off"
    assert state(f"select.{PREFIX}_water_temperature") == "34"
    assert state(f"select.{PREFIX}_seat_temperature") == "37"
    assert state(f"select.{PREFIX}_dryer_temperature") == "40"
    assert state(f"sensor.{PREFIX}_dryer_output") == "40"


async def test_every_entity_is_named_in_both_languages(
    hass: HomeAssistant, toilet: FakeToilet, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    english = await async_get_translations(hass, "en", "entity", {DOMAIN})
    chinese = await async_get_translations(hass, "zh-Hans", "entity", {DOMAIN})
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert len(entities) == 59
    for item in entities:
        key = f"component.{DOMAIN}.entity.{item.domain}.{item.translation_key}.name"
        assert not CHINESE.search(english[key])
        assert CHINESE.search(chinese[key])
        assert not CHINESE.search(item.original_name)


async def test_chinese_home_assistant_shows_chinese(
    hass: HomeAssistant, toilet: FakeToilet, entry: MockConfigEntry
) -> None:
    hass.config.language = "zh-Hans"
    await setup(hass, entry)
    names = {state.name for state in hass.states.async_all("button")}
    assert any(name.endswith("大冲水") for name in names)


async def test_risky_entities_are_disabled(
    hass: HomeAssistant, toilet: FakeToilet, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    registry = er.async_get(hass)
    for domain, key in (
        ("button", "factory_reset"),
        ("switch", "voice_control"),
        ("select", "dryer_level"),
        ("select", "light_brightness"),
        ("select", "radar_sensitivity"),
    ):
        entity_id = registry.async_get_entity_id(domain, DOMAIN, f"{ADDRESS}_{key}")
        assert registry.async_get(entity_id).disabled


async def test_commands(
    hass: HomeAssistant, toilet: FakeToilet, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    assert toilet.commands == []  # Setting up must never move or start anything.
    await call(hass, "button", "press", "full_flush")
    await call(hass, "select", "select_option", "seat_temperature", option="40")
    await call(hass, "switch", "turn_on", "automatic_mode")
    assert toilet.commands == [b"\x07\0\0\0", b"\x30\x03\0\0", b"\x08\x01\0\0"]
    assert hass.states.get(f"switch.{PREFIX}_automatic_mode").state == "on"
    assert not any(response for _, response in toilet.writes)


async def test_night_light_never_toggles_the_wrong_way(
    hass: HomeAssistant, toilet: FakeToilet, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    await call(hass, "switch", "turn_on", "night_light")
    await call(hass, "switch", "turn_on", "night_light")
    assert toilet.commands == [b"\x1a\x01\0\0"]
    # Switched off with the remote, without telling Home Assistant.
    toilet.frames[1][1] = 0
    await call(hass, "switch", "turn_off", "night_light")
    assert len(toilet.commands) == 1
    toilet.silent = True
    with pytest.raises(HomeAssistantError):
        await call(hass, "switch", "turn_on", "night_light")
    assert len(toilet.commands) == 1


async def test_pushed_changes_show_immediately(
    hass: HomeAssistant, toilet: FakeToilet, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    toilet.push(status(1))
    await hass.async_block_till_done()
    assert hass.states.get(f"binary_sensor.{PREFIX}_occupied").state == "off"


async def test_reconnects_after_a_drop(
    hass: HomeAssistant, toilet: FakeToilet, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    toilet.drop()
    await hass.async_block_till_done()
    assert hass.states.get(f"binary_sensor.{PREFIX}_connection").state == "off"
    await call(hass, "button", "press", "stop")
    assert toilet.connect_calls == 2
    assert toilet.commands == [b"\x09\0\0\0"]


async def test_failed_command_is_reported(
    hass: HomeAssistant, toilet: FakeToilet, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    toilet.fail_write = True
    with pytest.raises(HomeAssistantError):
        await call(hass, "button", "press", "stop")


@pytest.mark.parametrize(
    ("attribute", "value"),
    [
        ("in_range", False),
        ("silent", True),
        ("fail_connect", True),
        ("has_service", False),
    ],
)
async def test_setup_retries_and_leaves_no_connection(
    hass: HomeAssistant,
    toilet: FakeToilet,
    entry: MockConfigEntry,
    attribute: str,
    value: bool,
) -> None:
    setattr(toilet, attribute, value)
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert not toilet.is_connected


async def test_unload_disconnects(
    hass: HomeAssistant, toilet: FakeToilet, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert not toilet.is_connected


async def test_raw_command_action(
    hass: HomeAssistant, toilet: FakeToilet, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    data = {"config_entry_id": entry.entry_id, "command": "0A", "d1": 3}
    await hass.services.async_call(DOMAIN, "send_command", data, blocking=True)
    assert toilet.commands == [b"\x0a\x03\0\0"]
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "send_command", data | {"config_entry_id": "x"}, blocking=True
        )
    for bad in ({"command": "100"}, {"command": "zz"}, {"d1": 256}):
        with pytest.raises(Exception, match=r"expected|value"):
            await hass.services.async_call(
                DOMAIN, "send_command", data | bad, blocking=True
            )
    assert len(toilet.commands) == 1


async def test_diagnostics_hide_the_address(
    hass: HomeAssistant, toilet: FakeToilet, entry: MockConfigEntry
) -> None:
    await setup(hass, entry)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["state"]["occupied"] is True
    assert ADDRESS not in str(result)
