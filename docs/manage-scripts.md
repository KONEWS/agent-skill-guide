# 管好 Skill 附带的脚本

[回到首页](../README.md) · [创建 Skill](create-a-skill.md) · [月下集与 Hermes 实例](hermes-yuexiaji.md)

这次练习只改一个需求。原来查重会返回记录位置，现在有人希望**只知道有几条重复，不显示位置**。仓库已经实现这个改动，可以边运行边看每一步如何配合。

## 1. 先查脚本在哪，谁在调用

以下命令在仓库根目录运行。

```sh
python tools/skills.py list
git grep -n -F "check.py"
python skills/check-csv-keys/scripts/check.py --help
```

第一条命令按目录列出 Skill 和 `scripts/` 下的文件。第二条命令在 Git 跟踪的全部文件中找引用，包括首页和教程。最后一条命令查看实际参数。清单里有文件，只说明它存在。改名或移除前，还要检查仓库之外的调用者，如定时任务。

| 位置 | 放什么 | 何时改 |
| --- | --- | --- |
| [skills/check-csv-keys/SKILL.md](../skills/check-csv-keys/SKILL.md) | 用户说“只要数量”时如何选择参数 | 触发条件或结果解释变化 |
| [scripts/check.py](../skills/check-csv-keys/scripts/check.py) | 解析 CSV、校验、计数、输出 JSON | 输入格式、规则或参数变化 |
| [assets/orders.csv](../skills/check-csv-keys/assets/orders.csv) | 能公开复现问题的虚构输入 | 新增典型用例 |
| [tests/test_csv_keys.py](../tests/test_csv_keys.py) | 用真实命令检查结果、退出码和原文件 | 每次修复或扩展行为 |
| [tools/skills.py](../tools/skills.py) | 新建目录、盘点脚本 | 仓库维护方式变化 |

脚本只服务一个 Skill 时就跟它放在一起。多个 Skill 都要复用的程序可以单独打包并注明安装版本。把 `../../tools/` 写进 Skill 会导致只复制该 Skill 后找不到脚本。

## 2. 给旧命令加能力，保留原来的结果

先运行旧命令，再要求只返回计数。

```sh
python skills/check-csv-keys/scripts/check.py skills/check-csv-keys/assets/orders.csv --column order_id
python skills/check-csv-keys/scripts/check.py skills/check-csv-keys/assets/orders.csv --column order_id --max-examples 0
```

| 参数 | `rows` | `duplicate_records` | `examples` |
| --- | ---: | ---: | --- |
| 省略 | 3 | 1 | `[[1, 3]]` |
| `--max-examples 0` | 3 | 1 | `[]` |

两个结果都正确。第二个结果中，位置列表为空，仍然存在一条重复记录。如果 Agent 以前用 `if examples` 判断是否重复，这次就会出错。

可以按下面的顺序阅读[脚本](../skills/check-csv-keys/scripts/check.py)，再给自己的脚本增加选项。

1. 在 `main()` 声明可选参数。默认值 5 保留原有行为，`choices=range(6)` 只接受 0–5。
2. 在 `check()` 里，限制条件只控制向 `examples` 添加位置。全部记录都要参与计数。相同值出现三次时，第二次和第三次都计入重复。
3. 每次成功向标准输出写一个 JSON 对象。保留原字段和含义。遇到缺列、空编号、编码错误或列数异常时，写标准错误并退出 2，避免输出半份报告。
4. 在 Skill 中注明何时传这个参数。调用时把路径、列名作为单独的参数传入，保留文件名里的空格。通过 Python 启动其他脚本时，可参考测试里的 `subprocess.run([...], timeout=10)`。

对大表要考虑内存。示例逐条读 CSV，但会保存每个不同编号的首次位置。限制输出条数只会缩小结果。若唯一编号多到内存容纳不下，可将首次位置存入临时 SQLite 表，并在成功或失败后清理临时数据。

## 3. 先单测，再跑全部

```sh
python -m unittest discover -s tests -p "test_csv_keys.py" -v
python -m unittest discover -s tests -v
```

测试检查实质行为。带前导零的 `001` 和 `1` 要区分，含换行的字段仍算一条，`--max-examples 0` 只隐藏位置，越界参数必须失败。测试还会比较运行前后的输入字节。修改脚本时，先用一个能复现问题的输入补测试，再修实现。

再给 Agent 一条真实请求，例如“只告诉我订单号有几条重复，别显示位置”。观察它是否选择了新参数。脚本测试通过，也可能出现 Agent 仍使用旧命令的问题。

## 4. 管理环境与有副作用的操作

- **解释器和依赖**　这里的脚本只用 Python 3.10+ 标准库。加入第三方依赖时，在 Skill 里写明版本和安装方法，把锁文件与脚本一起交付。在新建的虚拟环境里按锁文件重装并跑一遍测试，避免依赖作者电脑上碰巧装过的库。
- **配置和凭据**　允许用户指定普通参数。敏感值从执行环境的密钥管理或受控配置中读取，不放进命令行示例、日志或样本。仓库的 `.local/` 用于忽略临时数据，仍要检查即将提交的文件。
- **写文件或调用外部服务**　先给出变更清单。若支持 `--dry-run`，测试它确实没有写入。执行前确认目标、范围与授权。写入超时时先核对结果，只有明确可重试时才有限次重试。可参考[月下集的回执处理](hermes-yuexiaji.md#写操作超时怎么办)。

更多脚本接口设计示例见 [Agent Skills 的脚本指南](https://agentskills.io/skill-creation/using-scripts)。

## 5. 发布、回滚和移除

用一个提交保存同一项改动的调用说明、实现和测试。下面的命令用来审查查重功能的修改。

```sh
git status --short
git diff -- skills/check-csv-keys tests/test_csv_keys.py
git add -- skills/check-csv-keys/SKILL.md skills/check-csv-keys/scripts/check.py tests/test_csv_keys.py
git diff --cached --check
git diff --cached
```

只在暂存区内容符合预期时提交。记录验收通过的提交号和实际使用该版本的 Agent。发布时同步整个 Skill 目录，从目标环境运行样本，并用一条用户请求确认 Agent 能找到新版本。

- **改名**　先用 `git grep` 找旧名字。更新脚本入口、Skill、样本命令、测试和外部任务。若无法同时切换调用者，可在迁移期保留旧入口并转发到新实现。
- **回滚**　在干净的维护分支中，用 `git log --oneline -- skills/check-csv-keys` 找到引入问题的独立提交。执行 `git revert <提交号>`，把占位符换成该提交号。重新测试并将修复版本同步到实际加载目录。回滚代码不会撤销已发生的外部写入。
- **移除**　核对外部调用者已迁走，先在测试环境停用，再移除引用和文件。确认能力列表里没有旧副本，其他 Skill 的测试仍然通过。
