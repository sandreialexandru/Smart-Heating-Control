# Contributing

*Română: [CONTRIBUTING.ro.md](CONTRIBUTING.ro.md)*

- **A bug**: open an issue with the *Bug report* form. Issues are for bugs
  only.
- **A question about the setup**: ask in the
  [Q&A discussions](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/q-a).
- **An idea or a feature request**: propose it in the
  [Ideas discussions](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/ideas),
  where others can add their vote and say how their setup would use it.
- **A translation**: in [issue #12](https://github.com/sandreialexandru/Smart-Heating-Control/issues/12)
  or as a pull request.

## How feature requests are decided

Smart Heating Control is a heating control integration, not a framework where
each house builds its own algorithm out of parameters. It is built to work the
same way for every house: one set of rules, tested together, that controls the
heating through the climate entities and helpers you already have. Every option
added is one more thing every user meets in the settings, and one more
combination that has to keep working with all the others, release after
release.

The problem has to be general, not only the solution. A request is weighed by
these questions:

- **Does it help many houses, or is it a safety need?** A need tied to one
  device, one integration or one way of living may be real and still not
  belong in the core.
- **Is the gap in SHC, or in another integration?** SHC works with what the
  devices report through the standard attributes of Home Assistant (the
  target, the presets, `hvac_action`). Working reliably with what they report,
  quirks included (slow confirmations, a TRV that repeats an old target, the
  limits of a device), is the job of SHC. Filling in what another integration
  does not report is not: that belongs in that integration, and until then a
  Home Assistant helper (a template entity, a Threshold sensor) can give SHC
  what it needs.
- **Can it be done already?** Many particular needs are covered by what SHC
  exposes: the occupancy template, the calendar, the services and the
  `advanced_climate_decision_changed` event. The answer to a request is often
  an example of how. Automations that react to SHC (a notification, a light)
  are fine; automations that change the thermostats behind its back are not,
  since two controllers on one thermostat end up fighting.
- **What does it cost the others?** A change that adds complexity or risk to
  the core, to the order of the rules, or to the learning, must bring enough
  to everyone to be worth it. What people have set up keeps working: options
  are not taken away.

What is not in scope: monitoring or controlling equipment other than the
heating (boilers, meters, other integrations), and turning the panel into an
editable dashboard. The card can be placed on your own dashboard next to any
other card.

The goal is not to cover every possible heating setup, but to be a good
general one: features that are done well, tested and consistent, and a default
setup that stays simple.

A request that is not taken is not a judgement of the need or of the person.
It is how the integration stays reliable for everyone who runs it, and the
answer says why and, when there is one, how to get there with what exists. The
votes and the setups in the
[Ideas discussions](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/ideas)
show how many houses an idea would help.

## Pull requests

- **Against `dev`**, not `main`: `main` holds the released versions only.
- **A new function: discuss it first** in the
  [Ideas discussions](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/ideas).
  The same three questions as for a request apply, and a PR is easier to
  accept when the approach was agreed before the code was written.
- **Fixes and translations are welcome directly.** `translations/en-GB.json`
  is not written by hand: it is `en.json` in British English (holiday for
  vacation, bank holiday for a public holiday), made again after a change of
  `en.json`; a test checks it.
- **What a PR brings with it:** tests for what it changes and a line in the
  *Unreleased* section of `CHANGELOG.md`. The documentation is updated by the
  project; the version is not changed in a PR: it is set at release.
- **It works the same for every house:** no device- or setup-specific
  branches, no limits or margins nobody agreed on.
- **Tested in your own Home Assistant**, not only by the automatic tests.

A PR that is not merged is not a judgement of the work: the same reasons as
for a request apply.
