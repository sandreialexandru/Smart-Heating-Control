# Hush Climate Control — development plan

Derived from [Smart Heating Control](https://github.com/sandreialexandru/Smart-Heating-Control) by sandreialexandru, under the MIT license. Preserve LICENSE and upstream history.

## Status
Development fork; upstream heating behavior is unchanged. Cooling is not yet implemented. Do not install as a separate integration until namespace isolation and validation are complete. Do not publish upstream artifacts as Hush releases.

## Phase 1: isolate the existing integration
- Rename `custom_components/advanced_climate` and all runtime domain references to `hush_climate`, including services, websocket commands, events, storage keys, unique IDs, frontend routes and custom element names. Do not retain legacy resource cleanup paths that could affect the upstream installation.
- Update manifest, HACS metadata, packaging, CI, documentation, branding and repository links together. Preserve upstream attribution and remove inherited funding links from Hush-specific branding without changing the license.
- Run existing regression tests, HACS validation and hassfest; test installation alongside upstream using different thermostats or read-only mode. Prevent dual ownership of equipment.

## Phase 2: extend existing logic
- Add heat-only, cool-only and combined equipment capability detection using Home Assistant climate entity attributes and supported features.
- Keep existing heating rules as the regression baseline. Add separate cooling setpoints and invert only rules whose physics require it. Use native heat_cool ranges where supported; otherwise enforce configurable deadband, mode dwell and equipment protection.
- Distinguish rooms (sensors and priorities) from equipment zones (actuators). Never claim independent room control without independent equipment. Aggregate demand for shared equipment and avoid conflicting heating/cooling calls.
- Extend schedules, presence, manual holds, window protection, weather rules, learning, diagnostics, runtime and existing frontend for cooling. Keep optional features optional; use local processing and support Celsius/Fahrenheit.
- Add tests for missing sensors, unavailable thermostats, restart, manual override, conflicting demand, minimum run/off time, unit conversion and heating-only compatibility.

## Release gates
1. Namespace isolation and upstream tests pass.
2. Cooling and auto-mode tests pass; read-only simulation and real equipment testing complete.
3. Documentation, original branding, compatible packaging and public beta release.
4. Stable release and submission to HACS/default for Marketplace discovery, subject to approval.

Initial real-world test configuration: two HVAC zones with room sensors. All entity IDs must be selected by users through configuration, never hardcoded.
