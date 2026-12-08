# Infinitive for Home Assistant

A custom Home Assistant integration for monitoring and controlling Carrier Infinity thermostat zones through the local HTTP API provided by [Infinitive](https://github.com/acd/infinitive).

This repository contains the Home Assistant integration only. It does not install or run Infinitive, connect to the furnace serial bus, or provide a TCP-to-serial bridge. Install and configure Infinitive separately, then point this integration at its reachable HTTP address.

## Features

Each configured zone gets a climate entity and shared equipment entities:

| Entity | What it reports |
| --- | --- |
| Thermostat | Current temperature and humidity, heat/cool targets, HVAC mode, and fan mode. Supports changing the supported setpoints and modes. |
| Mode | Human-readable operating stage such as `AC Compressor Stage 2`, `Heat Stage 1`, `Electric Heat`, `Fan`, or `Idle` when the API reports enough data. |
| Fan RPM | Air-handler blower speed in revolutions per minute. |
| Airflow | Air-handler airflow in cubic feet per minute. |
| AC Coil Temperature | Coil temperature reported by Infinitive, in °F. |
| AC Outdoor Temperature | Outdoor temperature reported by the AC equipment, in °F. |
| AC Compressor Stage | Numeric compressor stage reported by Infinitive. Zero means no compressor stage is active. |
| Auxiliary Heat | On/off state for the air handler's electric auxiliary heat. |

The equipment readings are shared by the HVAC system. If you configure multiple zones, each zone device gets its own entities for these shared readings.

## Requirements

- Home Assistant Core with custom integrations enabled.
- [Infinitive](https://github.com/acd/infinitive) running and connected to the Carrier Infinity system.
- Home Assistant must be able to reach Infinitive's HTTP API over the local network. The default Infinitive port is `8080`.
- The Infinitive API does not require credentials. Keep it on a trusted local network and do not expose it directly to the internet.

## Installation

### HACS: custom repository

1. Open **HACS → Integrations**.
2. Open the menu and choose **Custom repositories**.
3. Add this repository URL: `https://github.com/jefanell/ha-infinitive-integration`.
4. Select **Integration** as the category, then add the repository.
5. Find **Infinitive** in HACS and download it.
6. Restart Home Assistant.

After the repository is published, HACS can install updates from its releases or the default branch.

### Manual installation

1. Download the repository ZIP from GitHub and extract it.
2. Copy `custom_components/infinitive` into your Home Assistant configuration directory so the final path is:

   ```text
   <config>/custom_components/infinitive/
   ```

   The directory should contain `manifest.json`, `config_flow.py`, `climate.py`, and the other integration files directly. Avoid an extra nested `infinitive-integration` folder.
3. Restart Home Assistant.

To update manually, replace the existing `custom_components/infinitive` directory with the new version, then restart Home Assistant.

## Configuration

1. In Home Assistant, go to **Settings → Devices & services → Add integration**.
2. Search for **Infinitive**.
3. Enter:
   - **Host:** the hostname or IP address Home Assistant uses to reach Infinitive.
   - **HTTP port:** Infinitive's port, normally `8080`.
   - **Zone:** a thermostat zone number from `1` to `8`.
4. To add another thermostat zone, repeat these steps with its zone number.

Home Assistant rejects a zone entry if that host, port, and zone are already configured. The integration checks the zone API during setup.

## Climate controls

The climate entity uses Fahrenheit and supports `off`, `heat`, `cool`, and `auto` modes, plus `auto`, `low`, `med`, and `high` fan modes. It exposes heat and cool targets as a range. Infinitive accepts whole-degree setpoints, so Home Assistant values are rounded to the nearest whole degree before they are sent.

Infinitive's API also reports thermostat selections such as heat-pump-only or electric-heat-only. These are reflected in the read-only Mode sensor where applicable; they are not exposed as additional climate modes.

## Polling and availability

The integration polls each configured zone every 10 seconds. It keeps the previous valid zone reading through two consecutive API errors; after repeated errors, the entities become unavailable until communication recovers. Equipment endpoints are optional to the climate entity: if an air-handler or AC endpoint cannot be read, the climate entity can remain available while the related equipment entity has no reading.

The shared air-handler readings come from Infinitive's `/api/airhandler` endpoint. AC readings come from `/api/heatpump`. Zone readings come from `/api/zone/<zone>/config`.

## Troubleshooting

### Setup says it cannot connect

- Confirm Infinitive is running and Home Assistant can reach the configured host and port.
- From a device on the same network, open `http://<infinitive-host>:8080/` and confirm the Infinitive interface loads.
- Check the zone API at `http://<infinitive-host>:8080/api/zone/<zone>/config`. It should return JSON containing `currentTemp`, `mode`, `fanMode`, `heatSetpoint`, and `coolSetpoint`.
- Check that a firewall, VLAN rule, or container network policy allows Home Assistant to reach Infinitive.

### A shared equipment entity has no value

Confirm these endpoints return JSON:

```text
http://<infinitive-host>:8080/api/airhandler
http://<infinitive-host>:8080/api/heatpump
```

The API can return zero values while equipment is idle. A missing or malformed response leaves the related equipment entity without a current reading; it does not by itself take the thermostat climate entity offline.

### Temperature changes fail

The integration sends only the supported zone setpoint fields as integer Fahrenheit degrees. Check the Home Assistant log for the Infinitive response and confirm the API is reachable from Home Assistant.

## Privacy and network security

All requests are made from Home Assistant to the configured Infinitive host using local HTTP. This integration has no cloud service, analytics, or credential storage. The Infinitive API can change thermostat settings and has no authentication in the upstream API, so restrict access to trusted devices on your LAN and do not port-forward it to the public internet.

## Upstream project

Infinitive is a separate project that communicates with the Carrier Infinity system and provides the HTTP API used here: [github.com/acd/infinitive](https://github.com/acd/infinitive). Review its documentation and protocol disclaimer before installing or operating it.

## License

No license has been specified for this integration repository. Public availability on GitHub does not by itself grant permission to reuse or redistribute its code. The upstream Infinitive project has its own license and terms.
