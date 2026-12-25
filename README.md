# Agent Skill 创建与脚本管理

一个 Skill 可以只用一份 `SKILL.md`。当一项任务需要反复执行同样的规则，例如逐行核对编号，再给它配一个脚本。

这份中文指南从两个问题入手。**Agent 怎么判断该做什么？脚本怎么保证每次算得一致？** 你可以先跑通示例，再给自己的任务写一份 Skill。

| 想做的事 | 从这里开始 |
| --- | --- |
| 第一次创建 Skill | [写出触发条件、操作步骤和验收用例](docs/create-a-skill.md) |
| 维护一组脚本 | [管理参数、依赖、测试、发布与回滚](docs/manage-scripts.md) |
| 查看能直接使用的 Skill | [CSV 编号查重](skills/check-csv-keys/SKILL.md) · [离线核对月下集媒体](skills/yuexiaji-media-lookup/SKILL.md) |
| 在 Hermes 中加载示例 | [接入 Hermes 并理解月下集 API](docs/hermes-yuexiaji.md) |

## 先跑一次查重

准备 Python 3.10 或更高版本。示例只用标准库，没有第三方依赖。如果你的 Python 命令是 `python3` 或 `py -3`，相应替换 `python` 即可。

有仓库访问权限的读者可以用 Git 下载。已有本地副本时，直接进入仓库根目录，跳过这两行。

```sh
git clone https://github.com/KONEWS/agent-skill-guide.git
cd agent-skill-guide
```

[样本](skills/check-csv-keys/assets/orders.csv) 中三条订单的编号依次是 `001`、`002`、`001`。

```sh
python skills/check-csv-keys/scripts/check.py skills/check-csv-keys/assets/orders.csv --column order_id
```

```json
{"rows": 3, "duplicate_records": 1, "examples": [[1, 3]]}
```

[脚本](skills/check-csv-keys/scripts/check.py) 给出可复核的位置。[Skill](skills/check-csv-keys/SKILL.md) 告诉 Agent 如何向人解释结果。

> 共检查 3 条订单。第 3 条与第 1 条的编号相同，原文件已保留。

把 `order_id` 换成不存在的 `customer_id` 再试一次。脚本会以退出码 2 结束。这时 Agent 应提示核对列名。用这个小实验可以发现把“检查失败”误报为“没有重复”的问题。

## 再创建自己的 Skill

下面的命令会在 `skills/summarize-changes/` 中新建 `SKILL.md`，遇到同名目录会停止。它只创建本地文件。

```sh
python tools/skills.py new summarize-changes --description "用户提供提交摘要并要求写更新说明时，整理面向用户的变化。" --instructions "按新增、修复分组，省略空组。仅引用给出的事实，未说明发布状态时不要称已上线。"
```

查看 [创建教程](docs/create-a-skill.md) 中的试用请求，验证它能否区分“写更新说明”和“执行发布”。

## 平时用到的命令

| 命令 | 作用 |
| --- | --- |
| `python tools/skills.py list` | 列出 `skills/` 下的 Skill 及随附脚本，不执行它们 |
| `python tools/skills.py new --help` | 查看创建参数，`--scripts` 会额外建一个空脚本目录 |
| `python -m unittest discover -s tests -v` | 运行两个示例和管理工具的离线测试 |

`skills/` 下的每个子目录可独立带走。`tools/` 和 `tests/` 供仓库维护者使用。克隆仓库不会自动把 Skill 安装进 Agent。需要在 Hermes 里试用时，按[加载步骤](docs/hermes-yuexiaji.md)配置。

两个示例都能离线运行。月下集示例使用虚构数据，仓库不含生产配置或真实收藏。
