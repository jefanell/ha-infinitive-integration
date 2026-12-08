# Infinitive Home Assistant integration

This custom integration connects Home Assistant to the HTTP API exposed by the Infinitive app. Keep the Infinitive app running; it provides the connection to the Carrier Infinity system.

## Install

Copy the `infinitive` directory into `/config/custom_components/infinitive/` on Home Assistant, then restart Home Assistant. Add the integration from **Settings → Devices & Services → Add Integration → Infinitive**.

Enter the Home Assistant host address used to reach Infinitive, HTTP port `8080`, and zone number `1` (or another supported zone from 1 to 8). The integration creates a climate entity with Fahrenheit temperature, heating/cooling setpoints, operating mode, and fan mode controls. Each zone device also includes shared equipment entities for active mode, fan RPM, airflow, AC coil and outdoor temperatures, AC compressor stage, and auxiliary heat status.

The mode sensor uses the AC stage when available, then the zone's reported stage and air-handler state. Air-handler readings come from Infinitive's `/api/airhandler` endpoint; AC readings come from Infinitive's `/api/heatpump` endpoint. Each configured zone exposes its own copy of these shared readings.

The Infinitive API supports direct thermostat changes. Use at your own risk and review the upstream project's protocol disclaimer.
