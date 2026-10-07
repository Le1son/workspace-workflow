"""只读检查明确填写的新机仓库路径；不扫描整盘、不访问远端。"""
import argparse, json, os, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--paths',type=Path,required=True)
parser.add_argument('--report',type=Path,default=ROOT/'outputs/新机项目现状.json')
args=parser.parse_args()
rows=json.loads(args.paths.read_text(encoding='utf-8-sig'))
if not isinstance(rows,list) or len({r['id'] for r in rows})!=len(rows):
    raise SystemExit('项目映射必须为列表，且业务ID不可重复')
env=dict(os.environ,GIT_OPTIONAL_LOCKS='0')
results=[]
for row in rows:
    result={'id':row['id'],'name':row.get('name',''),'path':row.get('path','')}
    path=Path(result['path']) if result['path'] else None
    # 空路径明确表示尚未恢复，禁止猜测旧用户目录或当前目录。
    if path is None: result['state']='未恢复'
    elif not path.is_absolute(): result['state']='路径必须为新机绝对路径'
    elif not path.is_dir(): result['state']='路径不存在'
    else:
        result['state']='已读取'
        for key, command in [('top',['rev-parse','--show-toplevel']),('branch',['branch','--show-current']),('head',['rev-parse','HEAD']),('status',['status','--porcelain=v1'])]:
            try:
                proc=subprocess.run(['git','--no-optional-locks','-C',str(path),*command],env=env,capture_output=True,encoding='utf-8',errors='replace',timeout=20)
            except (OSError,subprocess.TimeoutExpired):
                result['state']='Git不可用或检查超时'; break
            if proc.returncode:
                result['state']='非Git仓库' if key=='top' and 'not a git repository' in proc.stderr.lower() else '缺少有效HEAD或Git检查失败'
                result[key]={'exit_code':proc.returncode}; break
            result[key]=proc.stdout.strip()
        # Git会向父目录查找仓库；指定子目录必须显式标明归属，避免把新项目当父仓库。
        if isinstance(result.get('top'),str) and Path(result['top']).resolve()!=path.resolve():
            result['注意']='指定目录属于父仓库，请核实业务根目录'
        if result.get('head') and not result.get('branch'): result['branch']='detached'
    results.append(result)
report={'network_actions':False,'结果':results,'说明':'历史HEAD供比较；此工具不恢复代码、不验收业务。'}
args.report.parent.mkdir(parents=True,exist_ok=True)
args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
