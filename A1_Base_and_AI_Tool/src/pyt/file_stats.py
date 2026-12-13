#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""file_stats.py —— 目录文件统计 + 简单绘图（零第三方依赖）

用法
----
    python file_stats.py [目标目录] [--top N] [--out 输出目录]

    目标目录缺省时自动向上寻找包含 .git 的仓库根目录；
    找不到则退回到脚本所在目录。

产物
----
    <输出目录>/file_stats.csv   各扩展名统计明细（便于二次处理）
    <输出目录>/file_stats.svg   扩展名占用空间柱状图
                                （若环境里有 matplotlib 则改出 PNG）

示例
----
    python file_stats.py . --top 8
    python file_stats.py D:\\wode\\workplacegit\\placetest\\a\\zzelab --out .\\output
"""

from __future__ import annotations

import argparse
import csv
import os
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

# 统计时跳过的目录：版本库、缓存、虚拟环境、依赖目录
SKIP_DIRS = {
    ".git", ".svn", ".hg", "__pycache__", ".mypy_cache", ".pytest_cache",
    ".ruff_cache", ".venv", "venv", ".env", "env", "node_modules",
    ".idea", ".vscode", "dist", "build", ".ipynb_checkpoints", ".tox",
    "output",  # 本脚本的产物目录，避免把自己统计进去
}

# 扩展名 -> 类别，未命中的归入 "other"
CATEGORY = {
    ".py": "code", ".pyw": "code", ".c": "code", ".h": "code", ".cpp": "code",
    ".hpp": "code", ".cc": "code", ".js": "code", ".ts": "code", ".java": "code",
    ".go": "code", ".rs": "code", ".sh": "code", ".ps1": "code", ".bat": "code",
    ".ipynb": "code", ".html": "code", ".css": "code", ".json": "code",
    ".yaml": "code", ".yml": "code", ".toml": "code", ".xml": "code",
    ".md": "doc", ".txt": "doc", ".rst": "doc", ".pdf": "doc",
    ".doc": "doc", ".docx": "doc", ".ppt": "doc", ".pptx": "doc",
    ".png": "media", ".jpg": "media", ".jpeg": "media", ".gif": "media",
    ".svg": "media", ".bmp": "media", ".webp": "media", ".mp4": "media",
    ".mp3": "media", ".wav": "media",
    ".csv": "data", ".tsv": "data", ".xlsx": "data", ".xls": "data",
    ".npy": "data", ".npz": "data", ".pt": "data", ".pth": "data",
    ".onnx": "data", ".db": "data", ".sqlite": "data", ".parquet": "data",
}
CATEGORY_LABEL = {
    "code": "代码", "doc": "文档", "media": "图像/音视频",
    "data": "数据", "other": "其他",
}


def human(n: float) -> str:
    """字节数 -> 人类可读字符串。"""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024.0 or unit == "TB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024.0
    return f"{n:.1f} TB"


def find_project_root(start: Path) -> Path:
    """向上寻找含 .git 的目录；找不到就返回 start 本身。"""
    for d in [start, *start.parents]:
        if (d / ".git").exists():
            return d
    return start


def is_venv_dir(d: Path) -> bool:
    """判断目录本身是不是虚拟环境：有 pyvenv.cfg 或带的解释器目录。"""
    return (
        (d / "pyvenv.cfg").is_file()
        or (d / "Scripts" / "python.exe").is_file()
        or (d / "bin" / "python").exists()
    )


def scan(root: Path, exclude: set[str] | None = None) -> list[tuple[Path, int, float]]:
    """遍历目录，返回 [(路径, 字节数, mtime)]，跳过噪声目录、虚拟环境、产物目录与符号链接。"""
    exclude = exclude or set()
    found: list[tuple[Path, int, float]] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        keep = []
        for d in sorted(dirnames):
            full = Path(dirpath, d)
            if d in SKIP_DIRS or str(full.resolve()) in exclude:
                continue
            try:
                if is_venv_dir(full):
                    continue
            except OSError:
                continue
            keep.append(d)
        dirnames[:] = keep
        for name in filenames:
            fp = Path(dirpath) / name
            try:
                st = fp.lstat()
            except OSError:
                continue
            if fp.is_symlink():
                continue
            found.append((fp, st.st_size, st.st_mtime))
    return found


def build_stats(files, top_n: int):
    """核心数据处理：按扩展名/类别聚合，算出占比与 Top N。"""
    by_ext: dict[str, list[int]] = defaultdict(list)   # 扩展名 -> [大小...]
    by_cat: dict[str, list[int]] = defaultdict(list)   # 类别   -> [大小...]

    for path, size, _mtime in files:
        ext = path.suffix.lower() or "(无扩展名)"
        cat = CATEGORY.get(path.suffix.lower(), "other")
        by_ext[ext].append(size)
        by_cat[cat].append(size)

    total_bytes = sum(size for _p, size, _m in files)
    total_count = len(files)

    rows = []
    for ext, sizes in by_ext.items():
        rows.append({
            "ext": ext,
            "count": len(sizes),
            "bytes": sum(sizes),
            "avg": statistics.fmean(sizes) if sizes else 0.0,
            "cat": CATEGORY.get(ext, "other"),
        })
    rows.sort(key=lambda r: (r["bytes"], r["count"]), reverse=True)
    for r in rows:
        r["bytes_pct"] = 100.0 * r["bytes"] / total_bytes if total_bytes else 0.0

    cats = []
    for cat, sizes in by_cat.items():
        cats.append({
            "cat": cat,
            "label": CATEGORY_LABEL.get(cat, cat),
            "count": len(sizes),
            "bytes": sum(sizes),
        })
    cats.sort(key=lambda r: r["bytes"], reverse=True)
    for c in cats:
        c["bytes_pct"] = 100.0 * c["bytes"] / total_bytes if total_bytes else 0.0

    largest = sorted(files, key=lambda t: t[1], reverse=True)[:top_n]
    sizes_all = [s for _p, s, _m in files]

    return {
        "total_bytes": total_bytes,
        "total_count": total_count,
        "avg_bytes": statistics.fmean(sizes_all) if sizes_all else 0.0,
        "median_bytes": statistics.median(sizes_all) if sizes_all else 0.0,
        "ext_rows": rows,
        "cat_rows": cats,
        "largest": largest,
    }


def ascii_bar(ratio: float, width: int = 28) -> str:
    filled = max(1, round(ratio * width)) if ratio > 0 else 1
    return "█" * filled + "·" * (width - filled)


def print_report(root: Path, st: dict, top_n: int) -> None:
    line = "=" * 78
    print(line)
    print(f"目录统计报告  {root}")
    print(f"生成时间      {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(line)
    print(f"文件总数      {st['total_count']:,}")
    print(f"总占用        {human(st['total_bytes'])}")
    print(f"平均大小      {human(st['avg_bytes'])}")
    print(f"中位大小      {human(st['median_bytes'])}")

    print("\n[1] 按类别汇总")
    print(f"{'类别':<12}{'文件数':>8}{'占用':>12}{'占比':>9}")
    print("-" * 78)
    for c in st["cat_rows"]:
        print(f"{c['label']:<12}{c['count']:>8}{human(c['bytes']):>12}{c['bytes_pct']:>8.1f}%")

    print(f"\n[2] Top {top_n} 扩展名（按占用空间）")
    print(f"{'扩展名':<14}{'文件数':>8}{'占用':>12}{'平均':>12}{'占比':>9}")
    print("-" * 78)
    for r in st["ext_rows"][:top_n]:
        print(f"{r['ext']:<14}{r['count']:>8}{human(r['bytes']):>12}"
              f"{human(r['avg']):>12}{r['bytes_pct']:>8.1f}%")

    print(f"\n[3] Top {top_n} 扩展名占比（条形图）")
    top_ratio = st["ext_rows"][0]["bytes_pct"] if st["ext_rows"] else 100.0
    for r in st["ext_rows"][:top_n]:
        ratio = r["bytes_pct"] / top_ratio if top_ratio else 0.0
        print(f"{r['ext']:<14}{ascii_bar(ratio)} {r['bytes_pct']:>5.1f}%")

    print(f"\n[4] 最大的 {top_n} 个文件")
    for path, size, mtime in st["largest"]:
        rel = path.relative_to(root) if path.is_relative_to(root) else path
        print(f"  {human(size):>10}  {time.strftime('%Y-%m-%d', time.localtime(mtime))}  {rel}")


def write_csv(path: Path, st: dict) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["extension", "category", "file_count", "total_bytes",
                    "total_human", "avg_bytes", "bytes_pct"])
        for r in st["ext_rows"]:
            w.writerow([r["ext"], r["cat"], r["count"], r["bytes"],
                        human(r["bytes"]), f"{r['avg']:.1f}", f"{r['bytes_pct']:.2f}"])


def write_chart(out_dir: Path, st: dict, top_n: int) -> Path:
    """优先用 matplotlib 出 PNG；没有就用内置 SVG 渲染，保证零依赖可跑。"""
    rows = st["ext_rows"][:top_n]
    try:
        import matplotlib
        matplotlib.use("Agg")
        from matplotlib import font_manager, rcParams
        import matplotlib.pyplot as plt

        # 中文显示：挑一个系统里真实存在的中文字体，否则标题/坐标轴会变成方块
        installed = {f.name for f in font_manager.fontManager.ttflist}
        for cand in ("Microsoft YaHei", "SimHei", "Noto Sans CJK SC",
                     "Source Han Sans SC", "DengXian", "SimSun"):
            if cand in installed:
                rcParams["font.sans-serif"] = [cand, "DejaVu Sans"]
                break
        rcParams["axes.unicode_minus"] = False

        fig_h = max(2.6, 0.42 * len(rows) + 1.2)
        fig, ax = plt.subplots(figsize=(8.0, fig_h), dpi=130)
        labels = [r["ext"] for r in rows][::-1]
        vals = [r["bytes"] / 1024.0 for r in rows][::-1]
        bars = ax.barh(labels, vals, color="#3b82f6")
        ax.set_xlabel("占用空间 (KB)")
        ax.set_title(f"文件占用空间 Top {len(rows)} 扩展名", fontsize=11)
        ax.bar_label(bars, fmt="%.1f", padding=3, fontsize=8)
        ax.margins(x=0.12)
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
        fig.tight_layout()
        out = out_dir / "file_stats.png"
        fig.savefig(out)
        plt.close(fig)
        return out
    except ImportError:
        pass

    # ---- 零依赖 SVG 回退 ----
    rows = st["ext_rows"][:top_n]
    pad_l, pad_r, pad_t, pad_b = 104, 116, 46, 26
    bar_h, gap = 22, 12
    width = 880
    max_v = max((r["bytes"] for r in rows), default=1) or 1
    height = pad_t + pad_b + len(rows) * (bar_h + gap)
    plot_w = width - pad_l - pad_r

    def esc(s: str) -> str:
        return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))

    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="Segoe UI, Microsoft YaHei, sans-serif">',
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
        f'<text x="{pad_l}" y="26" font-size="16" fill="#111827" font-weight="600">'
        f'文件占用空间 Top {len(rows)} 扩展名</text>',
        f'<text x="{pad_l}" y="42" font-size="11" fill="#6b7280">'
        f'共 {st["total_count"]} 个文件 · {human(st["total_bytes"])}</text>',
    ]
    for i, r in enumerate(rows):
        y = pad_t + i * (bar_h + gap)
        w = max(2.0, plot_w * (r["bytes"] / max_v))
        parts.append(
            f'<rect x="{pad_l}" y="{y}" width="{w:.1f}" height="{bar_h}" '
            f'rx="3" fill="#3b82f6" opacity="{0.95 - i * 0.05:.2f}"/>'
        )
        parts.append(
            f'<text x="{pad_l - 10}" y="{y + bar_h * 0.7:.0f}" font-size="12" '
            f'fill="#374151" text-anchor="end">{esc(r["ext"])}</text>'
        )
        parts.append(
            f'<text x="{pad_l + w + 8:.1f}" y="{y + bar_h * 0.7:.0f}" font-size="11" '
            f'fill="#6b7280">{human(r["bytes"])} · {r["bytes_pct"]:.1f}%</text>'
        )
    parts.append("</svg>")
    out = out_dir / "file_stats.svg"
    out.write_text("\n".join(parts), encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="目录文件统计 + 简单绘图（零依赖）")
    ap.add_argument("target", nargs="?", default=None, help="要统计的目录，默认项目根目录")
    ap.add_argument("--top", type=int, default=8, help="展示前 N 项，默认 8")
    ap.add_argument("--out", default=None, help="产物输出目录，默认 <目标目录>/output")
    args = ap.parse_args(argv)

    # 自检：明确打印用的是哪个解释器、会不会走 matplotlib 分支
    print(f"[环境] 解释器 {sys.executable}")
    try:
        import matplotlib
        print(f"[环境] matplotlib {matplotlib.__version__} -> 将输出 PNG")
    except ImportError:
        print("[环境] 无 matplotlib -> 将输出 SVG 兜底")

    start = Path(args.target).expanduser().resolve() if args.target else Path(__file__).resolve().parent
    if not start.is_dir():
        print(f"[错误] 不是有效目录: {start}", file=sys.stderr)
        return 2

    root = find_project_root(start) if not args.target else start
    out_dir = Path(args.out).expanduser().resolve() if args.out else root / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    files = scan(root, {str(out_dir.resolve())})
    elapsed = time.perf_counter() - t0

    if not files:
        print(f"[提示] {root} 下没有可统计的文件")
        return 0

    st = build_stats(files, max(1, args.top))
    print_report(root, st, max(1, args.top))

    csv_path = out_dir / "file_stats.csv"
    write_csv(csv_path, st)
    chart = write_chart(out_dir, st, max(1, args.top))

    print("\n[产物]")
    print(f"  CSV  -> {csv_path}")
    print(f"  图表 -> {chart}")
    print(f"  扫描耗时 {elapsed * 1000:.0f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
