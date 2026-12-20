"""运行 python3 check_shenlun.py，向标准输出打印 Markdown。异常时返回 1。"""
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

LIBRARY = Path(__file__).with_name("shenlun-sucai-ku.md")
EXPECTED = dict(zip("一二三四五六", (9, 19, 8, 5, 2, 1)))
STAMP = re.compile(r"[（(](\d{4}-\d{2}-\d{2})[）)]$")
SOURCE = re.compile(r"^\s*(?:>\s*)?(?:[-*+]\s*)?来源\s*[:：]\s*(.*)$")


def check(content):
    counts = Counter()
    names = {}
    titles = defaultdict(list)
    missing_source, missing_date, structure = [], [], []
    theme = current = None
    for line_no, line in enumerate(content.splitlines(), 1):
        heading = re.match(r"^(#{1,3})\s+(.+)", line)
        if heading:
            level, label = heading.groups()
            label = label.strip()
            current = None
            if level != "###":
                theme = None
                if level == "##":
                    match = re.fullmatch(r"主题([一二三四五六])\s*[:：]\s*(.+)", label)
                    if match:
                        theme = match[1]
                    if not match or theme in names:
                        structure.append(f"第 {line_no} 行主题异常或重复：{label}")
                    if match:
                        names[theme] = match[2]
                continue

            counts[theme] += 1
            title = " ".join(STAMP.sub("", label).split())
            current = f"第 {line_no} 行 {title}"
            titles[title].append(line_no)
            if theme is None:
                structure.append(f"未归类：{current}")
            stamp = STAMP.search(label)
            try:
                date.fromisoformat(stamp[1] if stamp else "")
            except ValueError:
                missing_date.append(current)
            missing_source.append(current)
        elif current:
            source = SOURCE.match(line)
            if source and source[1].strip(" 。.-—") not in ("", "无", "待补", "暂无"):
                missing_source.pop()
                current = None

    duplicates = [f"{title}（第 {', '.join(map(str, lines))} 行）"
                  for title, lines in titles.items() if len(lines) > 1]
    issues = [("重复标题（组）", duplicates), ("缺来源", missing_source),
              ("缺日期或日期无效", missing_date), ("结构异常", structure)]
    ok = counts == Counter(EXPECTED) and not any(items for _, items in issues)
    print("# 申论素材库检查报告\n")
    print(f"文件：`{LIBRARY.name}`　结论：{'通过' if ok else '需核查'}\n")
    print("| 主题 | 实测 | 基准 |\n|---|---:|---:|")
    for key, expected in EXPECTED.items():
        print(f"| {key}、{names.get(key, '缺失')} | {counts[key]} | {expected} |")
    if counts[None]:
        print(f"| 未归类 | {counts[None]} | — |")
    print(f"| **合计** | **{sum(counts.values())}** | **{sum(EXPECTED.values())}** |")
    print("\n## 核查明细\n")
    for name, items in issues:
        print(f"- {name}：{len(items)}")
        for item in items:
            print(f"  - {item}")
    print("\n按三级标题计数，去掉末尾日期并合并空白后全库查重。"
          "日期取标题末尾的（YYYY-MM-DD），来源取本条内非空的“来源”字段，含引用块。")
    return ok


if __name__ == "__main__":
    raise SystemExit(0 if check(LIBRARY.read_text(encoding="utf-8-sig")) else 1)
