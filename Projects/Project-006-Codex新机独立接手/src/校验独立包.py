"""校验GitHub版工作台；使用现行发行清单，不读取旧会话或旧包清单。"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--workspace', type=Path, default=ROOT.parents[1])
parser.add_argument('--report', type=Path, default=ROOT / 'outputs/独立包校验报告.json')
args = parser.parse_args()
workspace = args.workspace.resolve()
maintenance = workspace / 'Projects/Project-007-可迁移Workspace工作流'
errors = []
# 复用现行check的白名单、凭据模式、相对链接和语法边界，避免两套校验规则漂移。
proc = subprocess.run([sys.executable, str(maintenance / 'src/workspace.py'), 'check'],
                      capture_output=True, encoding='utf-8', errors='replace', timeout=30)
if proc.returncode:
    errors.append(proc.stderr.strip() or '发行文件检查失败')
files = None
if not errors:
    files = json.loads(proc.stdout)['files']
hashes = maintenance / 'assets/发行哈希清单.json'
hash_state = '仓库版不附固定哈希；请对照Git提交。离线pack版附哈希。'
if hashes.is_file():
    # 哈希清单必须覆盖现行发行文件，不能用旧230条清单误验新的知识版。
    rows = json.loads(hashes.read_text(encoding='utf-8'))
    expected = json.loads((maintenance / 'assets/发行文件清单.json').read_text(encoding='utf-8'))
    if len(rows) != len(expected) or {row['path'] for row in rows} != set(expected):
        errors.append('哈希清单与现行发行文件范围不同')
    for row in rows:
        path = (workspace / row['path']).resolve()
        if workspace not in path.parents or not path.is_file():
            errors.append('哈希目标缺失或越界')
        elif hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
            errors.append('文件SHA256不匹配：' + row['path'])
    hash_state = '已核对离线包SHA256'
report = {'result': '通过' if not errors else '需处理', 'files': files,
          'hash_check': hash_state, '原始会话依赖': False, 'network_actions': False,
          'errors': errors}
args.report.parent.mkdir(parents=True, exist_ok=True)
args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(report, ensure_ascii=False))
raise SystemExit(1 if errors else 0)
