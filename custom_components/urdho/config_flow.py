"""Find SAJ desks over Bluetooth and add them, one entry per desk."""

from typing import Any

from bleak.exc import BleakError
import voluptuous as vol

from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import callback
from homeassistant.helpers.selector import NumberSelector, NumberSelectorConfig

from .const import DEFAULT_HEIGHT_CM, DEFAULT_TARGET, DOMAIN, NAME_PREFIXES, SIT, STAND
from .desk import HEIGHT, Desk


class UrdhoConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._found: dict[str, BluetoothServiceInfoBleak] = {}

    async def async_step_bluetooth(self, info: BluetoothServiceInfoBleak) -> ConfigFlowResult:
        await self.async_set_unique_id(info.address)
        self._abort_if_unique_id_configured()
        self._found[info.address] = info
        self.context["title_placeholders"] = {"name": info.name}
        return await self.async_step_user()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            info = self._found[user_input[CONF_ADDRESS]]
            await self.async_set_unique_id(info.address, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            desk = Desk(lambda: None)
            try:
                await desk.connect(info.device)
                await desk.read(HEIGHT)
            except (TimeoutError, BleakError, ConnectionError):
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title="Standing Desk", data={CONF_ADDRESS: info.address}
                )
            finally:
                await desk.disconnect()

        if not self._found:  # added by hand, not discovered
            taken = self._async_current_ids(include_ignore=False)
            self._found = {
                info.address: info
                for info in async_discovered_service_info(self.hass)
                if info.address not in taken and (info.name or "").upper().startswith(NAME_PREFIXES)
            }
        if not self._found:
            return self.async_abort(reason="no_devices_found")
        choices = {address: f"{info.name} ({address})" for address, info in self._found.items()}
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_ADDRESS): vol.In(choices)}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(entry: ConfigEntry) -> OptionsFlow:
        return UrdhoOptionsFlow()


TARGETS = {f"preset_{n}": f"Preset {n}" for n in (1, 2, 3)} | {"height": "Height"}
HEIGHT_CM = NumberSelector(
    NumberSelectorConfig(min=50, max=150, step=0.1, unit_of_measurement="cm", mode="box")
)


class UrdhoOptionsFlow(OptionsFlow):
    """Where Sitting and Standing go: a preset, or a fixed height."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        options = self.config_entry.options
        fields = {}
        for posture in (SIT, STAND):
            target = options.get(posture, DEFAULT_TARGET[posture])
            height = options.get(f"{posture}_height", DEFAULT_HEIGHT_CM[posture])
            fields[vol.Required(posture, default=target)] = vol.In(TARGETS)
            fields[vol.Required(f"{posture}_height", default=height)] = HEIGHT_CM
        return self.async_show_form(step_id="init", data_schema=vol.Schema(fields))
