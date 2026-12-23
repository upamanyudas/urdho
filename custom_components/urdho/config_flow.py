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

from .const import CONF_SIT_PRESET, CONF_STAND_PRESET, DOMAIN, NAME_PREFIXES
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


class UrdhoOptionsFlow(OptionsFlow):
    """Which presets the Standing switch treats as sit and stand."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        options = self.config_entry.options
        presets = vol.In([1, 2, 3])
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SIT_PRESET, default=options.get(CONF_SIT_PRESET, 1)): presets,
                    vol.Required(
                        CONF_STAND_PRESET, default=options.get(CONF_STAND_PRESET, 2)
                    ): presets,
                }
            ),
        )
