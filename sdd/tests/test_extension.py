"""Coherencia de la extensión: manifiesto, comandos, hooks, rutas y códigos que citan los comandos.

Los comandos .md los ejecuta un agente, así que nada falla si apuntan a un archivo o comando que no existe.
Estos tests lo detectan. Ejecutar desde la raíz del kit:  python -m unittest discover -s sdd/tests
"""

import re
import unittest
from pathlib import Path

SDD = Path(__file__).resolve().parents[1]
MANIFEST = (SDD / "extension.yml").read_text(encoding="utf-8")
CHECKER = (SDD / "scripts" / "qa_check.py").read_text(encoding="utf-8")

# Comandos y eventos de hooks del núcleo de Spec Kit (verificados con specify 1.5.1).
CORE_COMMANDS = {"constitution", "specify", "clarify", "plan", "tasks", "implement", "analyze", "checklist", "converge"}
HOOK_EVENTS = {f"{when}_{cmd}" for when in ("before", "after") for cmd in CORE_COMMANDS}


def manifest_commands() -> dict[str, str]:
    """name -> file, leídos del bloque provides.commands (sin depender de PyYAML)."""
    pairs = re.findall(r"-\s*name:\s*(\S+)\s*\n\s*file:\s*(\S+)", MANIFEST)
    return dict(pairs)


def manifest_hooks() -> dict[str, str]:
    """evento -> comando."""
    block = MANIFEST.split("\nhooks:", 1)[1].split("\ntags:", 1)[0]
    return dict(re.findall(r"^  (\w+):\s*\n\s+command:\s*(\S+)", block, re.MULTILINE))


class ManifestTests(unittest.TestCase):
    def test_commands_exist_and_follow_naming(self):
        commands = manifest_commands()
        self.assertTrue(commands)
        for name, file in commands.items():
            self.assertRegex(name, r"^speckit\.qa\.[a-z]+$")
            self.assertTrue((SDD / file).is_file(), f"{name}: no existe {file}")
            self.assertEqual(Path(file).stem, name, f"{name}: el archivo debería llamarse {name}.md")

    def test_every_command_file_is_declared(self):
        declared = set(manifest_commands().values())
        for f in (SDD / "commands").glob("*.md"):
            self.assertIn(f"commands/{f.name}", declared, f"{f.name} no está en extension.yml")

    def test_hooks_use_known_events_and_declared_commands(self):
        hooks = manifest_hooks()
        self.assertTrue(hooks)
        for event, command in hooks.items():
            self.assertIn(event, HOOK_EVENTS, f"evento de hook desconocido: {event}")
            self.assertIn(command, manifest_commands(), f"{event} usa un comando no declarado: {command}")

    def test_speckit_version_is_declared(self):
        self.assertRegex(MANIFEST, r'speckit_version:\s*">=\d+\.\d+\.\d+"')


    def test_expected_qa_stages(self):
        self.assertEqual(set(manifest_commands()), {f"speckit.qa.{c}" for c in
                         ("review", "impact", "bdd", "tasks", "gate", "verify", "report")})
        self.assertEqual(manifest_hooks(), {
            "after_specify": "speckit.qa.review", "before_plan": "speckit.qa.impact",
            "after_plan": "speckit.qa.bdd", "after_tasks": "speckit.qa.tasks",
            "before_implement": "speckit.qa.gate", "after_implement": "speckit.qa.verify",
        })


class CommandFileTests(unittest.TestCase):
    def setUp(self):
        self.files = {name: (SDD / file).read_text(encoding="utf-8") for name, file in manifest_commands().items()}

    def test_frontmatter_description(self):
        for name, text in self.files.items():
            self.assertRegex(text, r'^---\ndescription: ".+"\n---\n', name)

    def test_command_placeholders_resolve(self):
        qa = {n.split(".")[-1] for n in manifest_commands()}
        for name, text in self.files.items():
            for ph in re.findall(r"__SPECKIT_COMMAND_([A-Z_]+)__", text):
                ph = ph.lower()
                if ph.startswith("qa_"):
                    self.assertIn(ph[3:], qa, f"{name}: __SPECKIT_COMMAND_{ph.upper()}__ no es un comando de la extensión")
                else:
                    self.assertIn(ph, CORE_COMMANDS, f"{name}: __SPECKIT_COMMAND_{ph.upper()}__ no es un comando de Spec Kit")

    def test_extension_paths_exist(self):
        for name, text in self.files.items():
            for rel in re.findall(r"\.specify/extensions/qa/([\w./-]+\.\w+)", text):
                self.assertTrue((SDD / rel).is_file(), f"{name}: no existe {rel} en la extensión")

    def test_cited_rule_codes_exist(self):
        for name, text in self.files.items():
            for code in set(re.findall(r"\b([EWR]\d{3})\b", text)):
                self.assertTrue(f'"{code}"' in CHECKER, f"{name}: cita {code}, que qa_check.py no emite")


if __name__ == "__main__":
    unittest.main()
