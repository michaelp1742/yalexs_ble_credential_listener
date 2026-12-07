"""The Yale Access Bluetooth Credential Listener integration."""

import logging
from types import ModuleType
from typing import TYPE_CHECKING

from yalexs_ble_activity_log import Brand

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.loader import async_get_integration

from .attribution import LockAttributor
from .const import CONF_ATTRIBUTION, CONF_LOCK_MODEL, DOMAIN, OWNER_DOMAIN
from .models import LOCK_MODELS

if TYPE_CHECKING:
    from homeassistant.components.yalexs_ble import YALEXSBLEConfigEntry

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SENSOR]

type YaleXSBLECredentialListenerConfigEntry = ConfigEntry[LockAttributor | None]


@callback
def async_loaded_owners(hass: HomeAssistant) -> dict[str, YALEXSBLEConfigEntry]:
    """Return the loaded yalexs_ble entries by lock address."""
    return {
        owner.data[CONF_ADDRESS]: owner
        for owner in hass.config_entries.async_loaded_entries(OWNER_DOMAIN)
    }


async def async_hook(hass: HomeAssistant) -> ModuleType | None:
    """Return the helpers module of the yalexs_ble that is loaded, or None if it has none."""
    integration = await async_get_integration(hass, OWNER_DOMAIN)
    try:
        # A direct import of homeassistant.components.yalexs_ble.helpers would load
        # the release's stock yalexs_ble when the loaded one is an override from
        # custom_components; the loader imports from the package that is loaded.
        return await integration.async_get_platform("helpers")
    except ImportError as err:
        # err.name names the module whose import failed, so it tells an absent helpers
        # module from a helpers module that fails its own imports, which is a broken
        # install.
        if err.name != f"{integration.pkg_path}.helpers":
            raise
        return None


async def async_setup_entry(
    hass: HomeAssistant, entry: YaleXSBLECredentialListenerConfigEntry
) -> bool:
    """Set up the entry, which runs nothing while its option is off."""
    if not entry.options[CONF_ATTRIBUTION]:
        entry.runtime_data = None
        return True
    address = entry.data[CONF_ADDRESS]
    if (owner := async_loaded_owners(hass).get(address)) is None:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN, translation_key="owner_not_loaded"
        )
    if (hook := await async_hook(hass)) is None:
        _LOGGER.warning(
            "The loaded Yale Access Bluetooth integration has no helpers module "
            "with async_register_attributor, so the credential listener for %s does "
            "not attribute the lock's changes",
            entry.title,
        )
        entry.runtime_data = None
        return True
    models = {model.key: model for model in LOCK_MODELS}
    # A stored key that no row has, such as one a later release removed, takes the
    # row for any other lock.
    model = models.get(entry.options[CONF_LOCK_MODEL], models["other"])
    # A yalexs_ble entry's runtime data may have no brand, and the records are then decoded as Brand.YALE.
    brand = getattr(owner.runtime_data, "brand", None)
    attributor = entry.runtime_data = LockAttributor(
        hass, address, model, Brand.YALE if brand is None else Brand(brand)
    )

    reload_scheduled = False

    @callback
    def _async_owner_changed() -> None:
        """Schedule one reload of this entry when the yalexs_ble entry changes state."""
        nonlocal reload_scheduled
        if reload_scheduled:
            return
        reload_scheduled = True
        # A reload started inside the yalexs_ble entry's listener loop can remove this
        # listener while the loop runs, and the loop then skips the listener after it.
        hass.loop.call_soon(hass.config_entries.async_schedule_reload, entry.entry_id)

    entry.async_on_unload(owner.async_on_state_change(_async_owner_changed))
    entry.async_on_unload(
        owner.runtime_data.lock.register_log_record_callback(
            attributor.async_log_record
        )
    )
    entry.async_on_unload(hook.async_register_attributor(hass, address, attributor))
    entry.async_on_unload(attributor.async_cancel)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: YaleXSBLECredentialListenerConfigEntry
) -> bool:
    """Unload a config entry."""
    if entry.runtime_data is None:
        # runtime_data is None when setup did not forward the platforms, and the option
        # is not read instead because the options flow stores its new value before the
        # reload that runs this unload.
        return True
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
