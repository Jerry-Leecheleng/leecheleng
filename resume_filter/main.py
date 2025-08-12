from __future__ import annotations

import argparse
import csv
import os
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
from pathlib import Path
from typing import Iterable, List, Tuple

from tqdm import tqdm

from .extractors import extract_text
from .filter import Criteria, evaluate_resume


SUPPORTED_EXTS = {".pdf", ".docx", ".txt", ".md"}


def iter_resume_files(root: str) -> Iterable[str]:
    for dirpath, _, filenames in os.walk(root):
        for name in filenames:
            ext = os.path.splitext(name)[1].lower()
            if ext in SUPPORTED_EXTS:
                yield os.path.join(dirpath, name)


def ensure_dir(path: str | None) -> None:
    if not path:
        return
    Path(path).mkdir(parents=True, exist_ok=True)


def copy_file(src: str, dst_dir: str) -> None:
    ensure_dir(dst_dir)
    base = os.path.basename(src)
    dst_path = os.path.join(dst_dir, base)
    try:
        shutil.copy2(src, dst_path)
    except Exception:
        # Fallback to copyfile
        try:
            shutil.copy(src, dst_path)
        except Exception:
            pass


def process_one(file_path: str, criteria: Criteria, save_text_dir: str | None) -> Tuple[str, dict]:
    text = extract_text(file_path)
    if save_text_dir:
        ensure_dir(save_text_dir)
        try:
            with open(os.path.join(save_text_dir, os.path.basename(file_path) + ".txt"), "w", encoding="utf-8") as f:
                f.write(text)
        except Exception:
            pass
    evaluation = evaluate_resume(text, criteria, file_path)
    return file_path, asdict(evaluation)


def main() -> None:
    parser = argparse.ArgumentParser(description="批量筛选简历（PDF/DOCX/TXT/MD）")
    parser.add_argument("--input", required=True, help="输入简历文件夹（递归扫描）")
    parser.add_argument("--criteria", required=True, help="筛选条件 JSON 文件")
    parser.add_argument("--output", required=True, help="结果 CSV 路径")
    parser.add_argument("--matched_dir", default=None, help="命中条件的文件复制到此目录")
    parser.add_argument("--unmatched_dir", default=None, help="未命中的文件复制到此目录")
    parser.add_argument("--save_text", default=None, help="将解析后的纯文本保存到此目录（调试用）")
    parser.add_argument("--workers", type=int, default=4, help="并发线程数")

    args = parser.parse_args()

    criteria = Criteria.from_json_file(args.criteria)

    files = list(iter_resume_files(args.input))
    if not files:
        print("未在输入目录中找到支持的简历文件。支持: .pdf .docx .txt .md")
        return

    ensure_dir(os.path.dirname(args.output) or ".")

    rows: List[dict] = []
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futures = [ex.submit(process_one, f, criteria, args.save_text) for f in files]
        for fut in tqdm(as_completed(futures), total=len(futures), desc="筛选中"):
            _, row = fut.result()
            rows.append(row)

    # Write CSV
    fieldnames = sorted({k for row in rows for k in row.keys()})
    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    # Copy files based on match
    if args.matched_dir or args.unmatched_dir:
        for row in rows:
            src = row["file_path"]
            if row.get("matched") and args.matched_dir:
                copy_file(src, args.matched_dir)
            elif not row.get("matched") and args.unmatched_dir:
                copy_file(src, args.unmatched_dir)

    # Summary
    total = len(rows)
    matched = sum(1 for r in rows if r.get("matched"))
    print(f"完成。共处理 {total} 份简历，命中 {matched} 份，命中率 {matched/total:.1%}")


if __name__ == "__main__":
    main()