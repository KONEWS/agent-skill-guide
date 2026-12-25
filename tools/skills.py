"""在当前仓库中创建 Skill 或列出随附脚本，不安装或执行它们。"""

import argparse
import json
import re
import sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "skills"


def create(name: str, description: str, instructions: str, scripts: bool) -> None:
    if len(name) > 64 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise ValueError("名称限 1–64 个小写字母、数字或分隔用的单连字符。")
    description = description.strip()
    if not 1 <= len(description) <= 1024 or len(description.splitlines()) != 1:
        raise ValueError("请用一行 1–1024 个字符说明用途和触发条件。")
    if not instructions.strip():
        raise ValueError("请提供具体执行步骤。")

    # 双引号让 123、on 以及含有冒号或井号的文字在 YAML 中保持字符串类型。
    content = (
        f"---\nname: {json.dumps(name)}\n"
        f"description: {json.dumps(description, ensure_ascii=False)}\n---\n\n"
        f"{instructions.strip()}\n"
    )
    folder = SKILLS / name
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "SKILL.md").write_text(content, encoding="utf-8", newline="\n")
    if scripts:
        (folder / "scripts").mkdir()
    print(f"skills/{name}/SKILL.md")


def inventory() -> None:
    for entry in sorted(SKILLS.glob("*/SKILL.md")):
        folder = entry.parent
        scripts = sorted(
            file.relative_to(folder).as_posix()
            for file in (folder / "scripts").rglob("*")
            if file.is_file() and "__pycache__" not in file.parts
        )
        print(folder.name, ", ".join(scripts) or "—", sep="\t")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="列出每个 Skill 目录中的脚本文件")
    new = commands.add_parser("new", help="创建最小 Skill，拒绝覆盖同名目录")
    new.add_argument("name", help="例如 summarize-changes")
    new.add_argument("--description", required=True, help="任务和触发场景")
    new.add_argument("--instructions", required=True, help="SKILL.md 的 Markdown 正文")
    new.add_argument("--scripts", action="store_true", help="同时创建空 scripts 目录")
    args = parser.parse_args()
    try:
        if args.command == "list":
            inventory()
        else:
            create(args.name, args.description, args.instructions, args.scripts)
    except FileExistsError:
        parser.error("目录已存在，未覆盖。请检查原目录或另选名称。")
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
