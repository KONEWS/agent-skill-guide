import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class SkillToolTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tool = self.root / "tools" / "skills.py"
        self.tool.parent.mkdir()
        shutil.copyfile(Path(__file__).resolve().parents[1] / "tools" / "skills.py", self.tool)

    def run_tool(self, *args):
        return subprocess.run(
            [sys.executable, self.tool, *args], cwd=self.root,
            capture_output=True, encoding="utf-8", timeout=10,
        )

    def test_create_and_list_without_executing(self):
        description = '归纳 "变更: #42" 这样的发布记录。'
        result = self.run_tool("new", "on", "--description", description,
                               "--instructions", "按日期分组。", "--scripts")
        self.assertEqual(result.returncode, 0, result.stderr)
        folder = self.root / "skills" / "on"
        text = (folder / "SKILL.md").read_text(encoding="utf-8")
        _, name, desc, end, body = text.split("\n", 4)
        self.assertEqual(json.loads(name.removeprefix("name: ")), "on")
        self.assertEqual(json.loads(desc.removeprefix("description: ")), description)
        self.assertEqual(end, "---")
        self.assertEqual(body.strip(), "按日期分组。")
        (folder / "scripts" / "demo.py").write_text(
            'open("unexpected", "w").close()', encoding="utf-8")
        listed = self.run_tool("list")
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertIn("scripts/demo.py", listed.stdout)
        self.assertFalse((self.root / "unexpected").exists())

    def test_never_overwrites_existing_directories(self):
        folder = self.root / "skills" / "my-skill"
        folder.mkdir(parents=True)
        original = folder / "SKILL.md"
        original.write_text("keep", encoding="utf-8")
        result = self.run_tool("new", "my-skill", "--description", "说明", "--instructions", "步骤")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(original.read_text(encoding="utf-8"), "keep")

    def test_invalid_input_creates_nothing(self):
        for name, desc, body in [
            ("../escape", "说明", "步骤"), ("a--b", "说明", "步骤"), ("a" * 65, "说明", "步骤"),
            ("valid", "  ", "步骤"), ("valid", "换\n行", "步骤"), ("valid", "说明", " "),
        ]:
            with self.subTest(name=name, desc=desc, body=body):
                result = self.run_tool("new", name, "--description", desc, "--instructions", body)
                self.assertEqual(result.returncode, 2)
        self.assertFalse((self.root / "skills").exists())
        self.assertFalse((self.root / "escape").exists())
