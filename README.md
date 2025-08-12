# leecheleng
主要是体验一下

## 批量筛选简历工具（PDF/DOCX/TXT/MD）

- 安装依赖：
```bash
pip install -r requirements.txt
```

- 准备筛选条件（可复制并修改示例）：`config/criteria.example.json`

- 运行：
```bash
python -m resume_filter.main \
  --input /path/to/resumes \
  --criteria config/criteria.example.json \
  --output out/results.csv \
  --matched_dir out/matched \
  --unmatched_dir out/unmatched \
  --save_text out/texts \
  --workers 4
```

- 输出：`out/results.csv` 包含每份简历的命中信息、提取到的联系方式、学历、经验年限估算等。

- 说明：
  - 支持格式：`.pdf .docx .txt .md`
  - 经验年限为启发式估算，建议用作初筛参考。
  - 可选地把命中/未命中的文件复制到分别的目录。
