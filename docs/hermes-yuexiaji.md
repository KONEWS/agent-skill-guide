# 在 Hermes 里用 Skill 核对月下集媒体

[回到首页](../README.md) · [查看 Skill](../skills/yuexiaji-media-lookup/SKILL.md) · [查看 Python 脚本](../skills/yuexiaji-media-lookup/scripts/lookup.py)

目标是让 Agent 回答“样本里月下集 #42 是哪部作品”。先在本机验证数据，再让 Hermes 调用同一份脚本。最后一节讨论以后接入写操作时的故障处理。

## 先在本机跑通

在仓库根目录运行，无需安装 Hermes、配置令牌或连接网站。

```sh
python skills/yuexiaji-media-lookup/scripts/lookup.py --id 42 --identity skills/yuexiaji-media-lookup/assets/identity.json --media skills/yuexiaji-media-lookup/assets/media.json
```

```json
{"id": 42, "title": "纸月列车", "mediaType": "anime"}
```

[身份样本](../skills/yuexiaji-media-lookup/assets/identity.json) 只摘录这次用到的权限，[媒体样本](../skills/yuexiaji-media-lookup/assets/media.json) 也删去了无关字段。所有内容都是虚构的。上面的结果仅说明两份样本能对上。

改一次输入，观察 Agent 应该如何回答。

| 只改这一项 | 退出码 | 应该怎么说 |
| --- | ---: | --- |
| 把最后的 `media.json` 换成 [missing.json](../skills/yuexiaji-media-lookup/assets/missing.json) | 3 | 这份响应中没有找到记录 |
| 保留原文件，把 `--id 42` 换成 `--id 43` | 4 | 样本编号与要查的编号不符，无法确认标题 |
| 把 `--id 42` 换成 `--id 0` | 2 | 需要月下集内部的正整数媒体编号 |

失败时不会在标准输出中给出作品信息。PowerShell 用 `$LASTEXITCODE` 查看上一条命令的退出码，Bash 用 `echo $?`。

## 在 Hermes 中加载

以下以默认配置的 Hermes 为例。若使用独立配置的 Agent，请在目标 Agent 的环境里检查它实际读取的配置与目录。只运行 Python 样本时可跳过这一步。

1. 把仓库放在 Hermes 能读到的位置。比如仓库在 `~/src/agent-skill-guide`，先在同一个运行环境执行上面的命令，确认 Python 和文件都可用。
2. 根据 [Hermes 的外部 Skill 目录说明](https://hermesagent.com/docs/user-guide/features/skills#external-skill-directories)，把仓库中 `skills/` 的实际路径加入 `~/.hermes/config.yaml`。已有 `skills` 或 `external_dirs` 时合并到原配置，保留已有项。

```yaml
skills:
  external_dirs:
    - ~/src/agent-skill-guide/skills
```

3. 执行 `hermes skills list`，检查是否出现 `yuexiaji-media-lookup`。在新会话中发送下面的请求。

> /yuexiaji-media-lookup 用自带的两份命中样本核对 #42，只返回样本中的编号、标题和类型。

4. 应得到“离线样本中，#42 是《纸月列车》（anime）”。再要求使用 `assets/missing.json`，确认 Agent 会报告未命中，不沿用上一次的标题。检查 Hermes 的终端工具记录，确认两次都实际运行了 `lookup.py`，退出码依次为 0 和 3。Skill 正文中已经给出示例答案，仅凭回答文字无法验证脚本执行。

若看不到工具记录，可以复制一份 `media.json`，把 `subject` 和 `subjects[0]` 中的标题同时改成自己取的名字。只告诉 Agent 新文件路径和编号，核对它能否读出新标题。这个检查能验证读到了新数据，实际执行方式仍以工具记录为准。

**找不到或跑错版本时**，先检查路径在 Hermes 所在机器上是否存在，再查是否有同名的本地或项目 Skill 覆盖了外部版本。若只允许试用一个 Skill，可以建一个单独目录，仅把 `yuexiaji-media-lookup/` 整个复制进去，让 `external_dirs` 指向它的父目录。外部目录可写时，Hermes 也可能更新其中的文件。只想提供固定版本时，可提供只读副本。

## 两份文件对应哪些真实请求

下表依据月下集代码版本 [b054a3f](https://github.com/KONEWS/yuxiaji/tree/b054a3f55fa88c7ca9ba587c837276f3aadc5380)。将来添加联网功能时，应把发请求和解析响应分开，这样仍可用同一批样本测试解析器。

| 步骤 | 请求或检查 | 原因 |
| --- | --- | --- |
| 确认身份 | [GET /api/agent](https://github.com/KONEWS/yuxiaji/blob/b054a3f55fa88c7ca9ba587c837276f3aadc5380/app/api/agent/route.ts) | 核对返回的 `agent`、`user`，并在 `permissions` 中查找 `media:read`。`endpoints` 只能说明有这个入口 |
| 确认编号 | `#42` 取数字 42，`#D42` 属于藏品 | 媒体编号和外部作品编号含义不同。无效的 `id` 可能落入列表查询，发请求前先拦截 |
| 读取单条 | [GET /api/agent/media?id=42](https://github.com/KONEWS/yuxiaji/blob/b054a3f55fa88c7ca9ba587c837276f3aadc5380/app/api/agent/media/route.ts) | 核对身份与 `subject.id`。HTTP 200 也可能是 `subject: null` 和 `subjects: []`。列表响应缺少 `subject`，不能当成未命中 |
| 返回结果 | 提取 `id`、`title`、`mediaType` | 避免把其他字段、存储链接和整份响应送入日志或对话 |

真实调用由受信任的客户端向已配置的月下集站点发送 Bearer 认证。密钥留在执行环境中。浏览器会话、MCP OAuth 和 Agent 凭据各有独立用途。取到 401 时检查身份配置，403 时核对权限并停止本次请求。离线 JSON 文件可被修改，不能作为线上授权依据。

按[权限实现](https://github.com/KONEWS/yuxiaji/blob/b054a3f55fa88c7ca9ba587c837276f3aadc5380/app/lib/agent-auth.ts)，Hikari 可以读取媒体，没有媒体删除、设备访问或标签管理权限。Nova 和 Codex 各用独立凭据。现在连接的是 Hermes，旧响应中的 `source` 或 `managedBy` 仍可能出现 `"openclaw"`。识别调用者要读 `agent`。

## 写操作超时怎么办

假设未来另一个已获授权的 Skill 要给 #42 修改备注。离线示例没有写入能力，也没有版本字段。以下是给脚本作者的演练。

1. 先读单条媒体，确认目标，保留 `subject.revision`。修改备注的 `PATCH /api/agent/media` 只带 `id`、`note` 和 `expectedRevision`，后者取刚读到的版本。[版本检查实现](https://github.com/KONEWS/yuxiaji/blob/b054a3f55fa88c7ca9ba587c837276f3aadc5380/app/lib/agent-gallery-write.ts)
2. 为这次操作分配唯一的 `Idempotency-Key`，长度 1–160 个字符。同一用户、同一 Agent 下跨接口共享键空间。保留重放所需的原始请求，避免把凭据和正文写入日志。
3. 提交后如果连接中断，用原身份查询 `GET /api/agent/operations?idempotencyKey=…`。按 [operation.nextAction](https://github.com/KONEWS/yuxiaji/blob/b054a3f55fa88c7ca9ba587c837276f3aadc5380/app/lib/agent-operations.ts) 处理。

| 返回值 | 脚本下一步 |
| --- | --- |
| `wait` | 等待 `retryAfterSeconds`，再查状态，达到本次等待上限后报告待确认 |
| `retry_same_request_and_key` | 等待指定时间，用原键和完全相同的请求有限次重试 |
| `replay_same_request` | 需要原回执时用原键重放原请求，核对返回的条目 |
| `read_resource_before_retry` | 停止写入，回读目标，核对备注和版本后再决定 |

查不到操作记录或无法确认状态时，保留原键并先核对资源。遇到 409 要区分版本冲突、处理中的请求和键已被其他内容占用。只有核对差异后决定提交一份有变化的新请求，才为它分配新键。

画廊上传还有额外约束。Agent 使用 `prepared-v1`，提交原图的 `sourceSha256`、展示图 `display` 和预览图 `wallPreview` 两份 WebP。重试须保留两张图的原始提交字节，原图归档由 Hermes 负责。具体限制见[月下集上传协议](https://github.com/KONEWS/yuxiaji/blob/b054a3f55fa88c7ca9ba587c837276f3aadc5380/SELF_HOSTING.md#agent-画廊上传)。
