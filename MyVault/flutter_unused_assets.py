#!/usr/bin/env python3
"""检测 Flutter 项目中在 pubspec.yaml 声明但代码中从未引用的资源文件。

用法:
    python flutter_unused_assets.py /path/to/flutter_project
    python flutter_unused_assets.py .                    # 当前目录
    python flutter_unused_assets.py . --delete           # 检测并删除未使用资源
    python flutter_unused_assets.py . --json             # JSON 格式输出
"""

import argparse
import glob as glob_mod
import json
import os
import re
import sys
from pathlib import Path


def parse_pubspec_assets(project_root: Path) -> list[str]:
    """从 pubspec.yaml 中解析声明的资源路径，展开目录通配符为完整文件列表。"""
    pubspec = project_root / "pubspec.yaml"
    if not pubspec.exists():
        print(f"错误: 找不到 {pubspec}", file=sys.stderr)
        sys.exit(1)

    content = pubspec.read_text(encoding="utf-8")

    # 匹配 flutter: 段下的 assets: 块（支持缩进层级变化）
    # 兼容格式：
    #   assets:
    #     - path/to/file.png
    #     - path/to/dir/
    pattern = r"^\s*assets\s*:\s*\n((?:\s*-\s*.+\n?)+)"
    match = re.search(pattern, content, re.MULTILINE)
    if not match:
        print("未在 pubspec.yaml 中找到 assets 声明。")
        return []

    lines = match.group(1).strip().split("\n")
    resolved: list[str] = []
    for line in lines:
        # 提取 - 后面的路径
        m = re.match(r"\s*-\s*(.+)", line)
        if not m:
            continue
        raw = m.group(1).strip()

        # 跳过注释行
        if raw.startswith("#"):
            continue

        full_path = project_root / raw

        if raw.endswith("/"):
            # 目录通配：展开为该目录下所有文件
            if full_path.is_dir():
                for f in full_path.rglob("*"):
                    if f.is_file():
                        resolved.append(str(f.relative_to(project_root)))
        else:
            if full_path.is_file():
                resolved.append(raw)
            else:
                print(f"警告: 资源文件不存在: {raw}", file=sys.stderr)

    return resolved


def collect_referenced_assets(project_root: Path) -> set[str]:
    """扫描所有 Dart 文件，收集代码中引用的资源路径。"""
    referenced: set[str] = set()

    # 各种 Flutter 资源引用模式
    # Image.asset('path'), AssetImage('path'), SvgPicture.asset('path'),
    # Lottie.asset('path'), 以及原始字符串中的 assets/ 路径
    patterns = [
        # Image.asset('assets/...')
        re.compile(r"Image\.asset\s*\(\s*['\"](.+?)['\"]"),
        # AssetImage('assets/...')
        re.compile(r"AssetImage\s*\(\s*['\"](.+?)['\"]"),
        # SvgPicture.asset('assets/...')
        re.compile(r"SvgPicture\.asset\s*\(\s*['\"](.+?)['\"]"),
        # Lottie.asset('assets/...')
        re.compile(r"Lottie\.asset\s*\(\s*['\"](.+?)['\"]"),
        # .asset('assets/...') — 通用 widget.asset 模式
        re.compile(r"\.asset\s*\(\s*['\"](.+?)['\"]"),
        # precacheImage(AssetImage('assets/...'))
        # 上面 AssetImage 已覆盖
        # pubspec.yaml 自身引用不算（已经排除 .yaml）
    ]

    for dart_file in project_root.rglob("*.dart"):
        # 跳过生成代码和第三方依赖
        path_str = str(dart_file)
        if any(skip in path_str for skip in [".dart_tool", ".pub", "build", ".generated"]):
            continue

        try:
            text = dart_file.read_text(encoding="utf-8")
        except Exception:
            continue

        for pattern in patterns:
            for m in pattern.finditer(text):
                asset_path = m.group(1)
                # 去掉可能的变量插值：'assets/${name}.png'
                if "$" not in asset_path:
                    referenced.add(asset_path)

    return referenced


def match_asset(declared: str, referenced: set[str]) -> bool:
    """检查声明的资源路径是否被任何引用路径匹配。"""
    for ref in referenced:
        if declared == ref:
            return True
        # 处理 pubspec 中声明目录路径(如 assets/images/)，
        # 而代码中引用完整路径(如 assets/images/foo.png) 的情况
        if ref.startswith(declared.rstrip("/") + "/"):
            return True
        if declared.startswith(ref.rstrip("/") + "/"):
            return True
    return False


def main():
    parser = argparse.ArgumentParser(
        description="检测 Flutter 项目中未使用的资源文件",
    )
    parser.add_argument(
        "project",
        type=Path,
        nargs="?",
        default=Path.cwd(),
        help="Flutter 项目路径 (默认: 当前目录)",
    )
    parser.add_argument(
        "--delete",
        action="store_true",
        help="删除未使用的资源文件",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="以 JSON 格式输出结果",
    )
    args = parser.parse_args()

    project_root: Path = args.project.resolve()
    if not project_root.is_dir():
        print(f"错误: 目录不存在: {project_root}", file=sys.stderr)
        sys.exit(1)

    # 1. 解析 pubspec.yaml
    declared = parse_pubspec_assets(project_root)
    if not declared:
        return

    # 2. 扫描 Dart 代码
    referenced = collect_referenced_assets(project_root)

    # 3. 对比
    unused = [asset for asset in declared if not match_asset(asset, referenced)]
    used = [asset for asset in declared if match_asset(asset, referenced)]

    if args.json:
        print(json.dumps({
            "project": str(project_root),
            "total": len(declared),
            "used": len(used),
            "unused": len(unused),
            "unused_files": [str(f) for f in unused],
            "used_files": [str(f) for f in used],
        }, ensure_ascii=False, indent=2))
        return

    # 4. 输出报告
    print(f"\n{'='*60}")
    print(f"Flutter 未使用资源检测")
    print(f"{'='*60}")
    print(f"项目: {project_root}")
    print(f"声明资源: {len(declared)} 个")
    print(f"已引用:   {len(used)} 个")
    print(f"未使用:   {len(unused)} 个")
    print(f"{'='*60}\n")

    if not unused:
        print("所有声明的资源文件都被引用了。")
        return

    for asset in sorted(unused):
        full_path = project_root / asset
        size_kb = ""
        if full_path.exists():
            size = full_path.stat().st_size
            size_kb = f" ({_format_size(size)})"
        print(f"  [未使用] {asset}{size_kb}")

    # 5. 删除
    if args.delete:
        print(f"\n即将删除 {len(unused)} 个未使用的资源文件...")
        confirm = input("确认删除？[y/N] ").strip().lower()
        if confirm != "y":
            print("已取消。")
            return
        deleted = 0
        for asset in unused:
            full_path = project_root / asset
            if full_path.exists():
                full_path.unlink()
                print(f"  已删除: {asset}")
                deleted += 1
        print(f"\n删除了 {deleted} 个文件。")


def _format_size(size: int) -> str:
    for unit in ("B", "KB", "MB"):
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


if __name__ == "__main__":
    main()
