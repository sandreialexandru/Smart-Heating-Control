"""Every translation of the integration has the keys and placeholders of English."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "custom_components" / "advanced_climate"
PLACEHOLDER = re.compile(r"\{[a-z_]+\}")


def _flat(data: dict, path: tuple[str, ...] = ()) -> dict[tuple[str, ...], str]:
    out: dict[tuple[str, ...], str] = {}
    for key, value in data.items():
        if isinstance(value, dict):
            out.update(_flat(value, (*path, key)))
        else:
            out[(*path, key)] = value
    return out


class TranslationsTest(unittest.TestCase):
    def test_same_keys_and_placeholders_as_english(self) -> None:
        english = _flat(json.loads((ROOT / "translations" / "en.json").read_text()))
        strings = _flat(json.loads((ROOT / "strings.json").read_text()))
        self.assertEqual(english, strings)
        files = sorted((ROOT / "translations").glob("*.json"))
        self.assertGreaterEqual(len(files), 6)
        for file in files:
            with self.subTest(language=file.stem):
                other = _flat(json.loads(file.read_text()))
                self.assertEqual(set(other), set(english))
                for key, text in english.items():
                    self.assertEqual(
                        sorted(PLACEHOLDER.findall(other[key])),
                        sorted(PLACEHOLDER.findall(text)),
                        key,
                    )


class NotificationTextsTest(unittest.TestCase):
    """The notifications and the Repairs details have every language of the card."""

    def test_every_language_has_every_text(self) -> None:
        import importlib.util

        def load(name: str):
            spec = importlib.util.spec_from_file_location(name, ROOT / f"{name}.py")
            assert spec and spec.loader
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module

        alerts = load("alerts")
        self.assertEqual(
            set(alerts.TEXTS),
            {
                "en",
                "en-GB",
                "ro",
                "de",
                "nl",
                "fr",
                "it",
                "es",
                "sv",
                "da",
                "ru",
                "hu",
                "cs",
                "pl",
                "uk",
            },
        )
        self.assertEqual(set(alerts.WEEKDAYS), set(alerts.TEXTS))
        for lang, texts in alerts.TEXTS.items():
            with self.subTest(language=lang):
                self.assertEqual(set(texts), set(alerts.TEXTS["en"]))
                for key, text in alerts.TEXTS["en"].items():
                    self.assertEqual(
                        sorted(PLACEHOLDER.findall(texts[key])), sorted(PLACEHOLDER.findall(text))
                    )
        self.assertEqual(alerts.language("de-CH"), "de")
        self.assertEqual(alerts.language("es-ES"), "es")
        self.assertEqual(alerts.language("sv"), "sv")
        self.assertEqual(alerts.language("sv-SE"), "sv")
        self.assertEqual(alerts.language("da"), "da")
        self.assertEqual(alerts.language("da-DK"), "da")
        self.assertEqual(alerts.language("ru"), "ru")
        self.assertEqual(alerts.language("ru-RU"), "ru")
        self.assertEqual(alerts.language("hu"), "hu")
        self.assertEqual(alerts.language("cs"), "cs")
        self.assertEqual(alerts.language("cs-CZ"), "cs")
        self.assertEqual(alerts.language("pl"), "pl")
        self.assertEqual(alerts.language("pl-PL"), "pl")
        self.assertEqual(alerts.language("uk"), "uk")
        self.assertEqual(alerts.language("uk-UA"), "uk")
        self.assertEqual(alerts.language("pt"), "en")
        self.assertEqual(alerts.language("en-GB"), "en-GB")
        self.assertEqual(alerts.language("en-gb"), "en-GB")
        self.assertEqual(alerts.language("en-US"), "en")
        self.assertEqual(
            alerts.alert_text("en-GB", "auto_vacation_on", {}, "x"),
            "Everyone has been away for a long time: the automatic holiday started.",
        )
        self.assertEqual(alerts.british("free days (holidays)"), "free days (bank holidays)")
        text = alerts.alert_text("fr", "battery_low", {"device": "TRV", "level": 9}, "x")
        self.assertEqual(text, "Batterie faible sur TRV (9 %).")
        text = alerts.alert_text(
            "de",
            "schedule_gap",
            {"days": ["sat", "sun"], "dates": ["2026-12-19", "2026-12-20"]},
            "x",
        )
        self.assertIn("Samstag 2026-12-19, Sonntag 2026-12-20", text)
        text = alerts.alert_text("cs", "battery_low", {"device": "TRV", "level": 9}, "x")
        self.assertEqual(text, "Slabá baterie: TRV (9 %).")
        text = alerts.alert_text(
            "cs",
            "schedule_gap",
            {"days": ["sat", "sun"], "dates": ["2026-12-19", "2026-12-20"]},
            "x",
        )
        self.assertIn("sobota 2026-12-19, neděle 2026-12-20", text)
        text = alerts.alert_text("pl", "battery_low", {"device": "TRV", "level": 9}, "x")
        self.assertEqual(text, "Niski poziom baterii urządzenia TRV (9%).")
        text = alerts.alert_text(
            "pl",
            "schedule_gap",
            {"days": ["sat", "sun"], "dates": ["2026-12-19", "2026-12-20"]},
            "x",
        )
        self.assertIn("sobota 2026-12-19, niedziela 2026-12-20", text)
        text = alerts.alert_text("uk", "battery_low", {"device": "TRV", "level": 9}, "x")
        self.assertEqual(text, "Низький заряд батареї пристрою TRV (9%).")
        text = alerts.alert_text(
            "uk",
            "schedule_gap",
            {"days": ["sat", "sun"], "dates": ["2026-12-19", "2026-12-20"]},
            "x",
        )
        self.assertIn("субота 2026-12-19, неділя 2026-12-20", text)


class BritishTest(unittest.TestCase):
    """en-GB.json is en.json in British English: a vacation is a holiday, a public
    holiday a bank holiday. After a change of en.json it is made again from it."""

    def test_made_from_english(self) -> None:
        import importlib.util

        spec = importlib.util.spec_from_file_location("alerts", ROOT / "alerts.py")
        assert spec and spec.loader
        alerts = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(alerts)

        def british(value):
            if isinstance(value, dict):
                return {k: british(v) for k, v in value.items()}
            return alerts.british(value)

        english = json.loads((ROOT / "translations" / "en.json").read_text())
        made = json.loads((ROOT / "translations" / "en-GB.json").read_text())
        self.assertEqual(made, british(english))
        self.assertEqual(made["entity"]["select"]["mode"]["state"]["vacation"], "Holiday")
        self.assertEqual(
            alerts.british("bank holidays and a vacation"), "bank holidays and a holiday"
        )


class ScenarioTextsTest(unittest.TestCase):
    def test_every_language(self) -> None:
        """Read from the code, not its layout (the mutation tests rewrite it)."""
        import ast

        tree = ast.parse((ROOT / "scenarios.py").read_text())
        texts = next(
            node.value
            for node in ast.walk(tree)
            if isinstance(node, (ast.Assign, ast.AnnAssign))
            and any(
                isinstance(t, ast.Name) and t.id == "_TEXTS"
                for t in (node.targets if isinstance(node, ast.Assign) else [node.target])
            )
        )
        found = ast.literal_eval(texts)
        self.assertEqual(
            set(found),
            {"en", "ro", "de", "nl", "fr", "it", "es", "sv", "da", "ru", "hu", "cs", "pl", "uk"},
        )
        for lang, keys in found.items():
            with self.subTest(language=lang):
                self.assertEqual(set(keys), set(found["en"]))
                for key, text in found["en"].items():
                    self.assertEqual(
                        sorted(PLACEHOLDER.findall(keys[key])), sorted(PLACEHOLDER.findall(text))
                    )
