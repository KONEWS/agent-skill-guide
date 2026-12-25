"""从两份离线响应中核对单条月下集媒体。"""

import argparse
import json
import sys
from pathlib import Path


def read_response(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("响应必须是 JSON 对象")
    return data


def fail(code, message):
    print(message, file=sys.stderr)
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", required=True, help="媒体编号的数字部分")
    parser.add_argument("--identity", type=Path, required=True, help="身份响应 JSON")
    parser.add_argument("--media", type=Path, required=True, help="单条媒体响应 JSON")
    args = parser.parse_args()
    if not args.id.isascii() or not args.id.isdecimal():
        parser.error("--id 需要正整数")

    try:
        media_id = int(args.id)
        if media_id <= 0:
            parser.error("--id 需要正整数")
        identity = read_response(args.identity)
        agent = identity.get("agent")
        permissions = identity.get("permissions")
        if identity.get("ok") is not True or not isinstance(agent, str) or not agent.strip():
            return fail(4, "无法确认 Agent 身份")
        if not isinstance(permissions, list) or "media:read" not in permissions:
            return fail(4, "缺少 media:read 权限")

        # 先确认权限，再打开媒体文件。只处理单条查询，不从列表中猜测结果。
        media = read_response(args.media)
        if media.get("agent") != agent:
            return fail(4, "媒体响应的 Agent 身份不匹配")
        subject = media["subject"]
        if subject is None and media.get("subjects") == []:
            return fail(3, "离线样本中未找到记录")
        if not isinstance(subject, dict) or type(subject.get("id")) is not int:
            return fail(2, "单条媒体数据格式错误")
        if subject["id"] != media_id:
            return fail(4, "媒体编号不匹配")
        for key in ("title", "mediaType"):
            if not isinstance(subject.get(key), str) or not subject[key].strip():
                return fail(2, "媒体标题或类型无效")
    except (OSError, ValueError, KeyError):
        return fail(2, "请检查文件路径、编号、JSON 格式和单条响应字段")

    result = {key: subject[key] for key in ("id", "title", "mediaType")}
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
