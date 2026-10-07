"""只读盘点Windows开发环境；只导出白名单配置，不联网、不安装、不读取登录凭据。"""
import argparse, json, os, re, shutil, subprocess, sys, platform, tomllib
# 注册表采集仅适用于 Windows；其他平台使用项目检查与通用工作台工具。
if sys.platform != "win32":
    raise SystemExit("环境采集只适用 Windows；其他系统请使用项目检查工具。")
import winreg
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from datetime import datetime

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--projects',type=Path,help='可选，明确指定项目路径JSON；不扫描整盘')
parser.add_argument('--report',type=Path,default=ROOT/'outputs/开发环境快照.json')
args=parser.parse_args()
home=Path.home()
data={'采集时间':datetime.now().astimezone().isoformat(),'平台':platform.platform(),'说明':'配置是当前用户和当前进程快照，不证明登录权限、运行中的服务或项目构建可用。','errors':[]}
data['命令入口']={name:shutil.which(name) for name in ['git','node','npm','pnpm','corepack','nvm','python','py','rg','code','cursor','pwsh','winget','ssh','docker','gh','bun','arkcli','codex']}
data['离线版本']={}
for name in ('git','node'):
    executable=data['命令入口'][name]
    if not executable: continue
    try:
        proc=subprocess.run([executable,'--version'],capture_output=True,encoding='utf-8',errors='replace',timeout=10)
        data['离线版本'][name]=proc.stdout.strip() if proc.returncode==0 else '版本读取失败'
    except Exception: data['errors'].append(name+'版本读取失败')
# 当前Python解释器是真实运行时；PATH内WindowsApps别名不执行，避免触发商店。
data['当前Python']={'executable':sys.executable,'version':sys.version.split()[0]}
registry_software=[]
for hive,keypath in [(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall'),(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall'),(winreg.HKEY_CURRENT_USER,r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall')]:
    try:
        with winreg.OpenKey(hive,keypath) as registry:
            for i in range(winreg.QueryInfoKey(registry)[0]):
                with winreg.OpenKey(registry,winreg.EnumKey(registry,i)) as sub:
                    row={}
                    for field in ('DisplayName','DisplayVersion','Publisher','InstallLocation'):
                        try: row[field]=winreg.QueryValueEx(sub,field)[0]
                        except OSError: pass
                    if row.get('DisplayName'): registry_software.append(row)
    except OSError: data['errors'].append('部分卸载注册表不可读')
data['软件注册表']=list({r['DisplayName']:r for r in registry_software}.values())
environment={}
for scope,hive,keypath in [('user',winreg.HKEY_CURRENT_USER,r'Environment'),('machine',winreg.HKEY_LOCAL_MACHINE,r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment')]:
    environment[scope]={}
    try:
        with winreg.OpenKey(hive,keypath) as k:
            for name in ('Path','NVM_HOME','NVM_SYMLINK','PNPM_HOME','JAVA_HOME','CODEX_HOME'):
                try: environment[scope][name]=winreg.QueryValueEx(k,name)[0]
                except OSError: environment[scope][name]=None
    except OSError: data['errors'].append(scope+'环境变量不可读')
data['持久环境变量']=environment
data['代理环境变量存在']={key:bool(os.environ.get(key)) for key in ('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY')}
data['Git配置白名单']={}
if data['命令入口']['git']:
    for key in ('core.autocrlf','core.longpaths','init.defaultBranch','pull.rebase','credential.helper','user.name','user.email'):
        proc=subprocess.run([data['命令入口']['git'],'--no-optional-locks','config','--get',key],capture_output=True,encoding='utf-8',errors='replace',timeout=10)
        data['Git配置白名单'][key]=bool(proc.returncode==0 and proc.stdout.strip()) if key.startswith('user.') else (proc.stdout.strip() if proc.returncode==0 else None)
node_exe=data['命令入口']['node']
data['Node全局包']=[]
if node_exe:
    module_root=Path(node_exe).parent/'node_modules'
    paths=list(module_root.glob('*/package.json'))+list(module_root.glob('@*/*/package.json'))
    for path in paths:
        try:
            package=json.loads(path.read_text(encoding='utf-8'))
            data['Node全局包'].append({'name':package.get('name'),'version':package.get('version')})
        except Exception: data['errors'].append('全局包元信息不可读：'+path.parent.name)
nvm_root=environment['user'].get('NVM_HOME') or environment['machine'].get('NVM_HOME')
data['NVM版本目录']=[p.name for p in Path(nvm_root).glob('v*') if p.is_dir()] if nvm_root else []
data['npm配置白名单']=[]
npmrcs=[home/'.npmrc']
if node_exe: npmrcs += [Path(node_exe).parent/'etc/npmrc',Path(node_exe).parent/'node_modules/npm/npmrc']
for path in npmrcs:
    if not path.is_file(): continue
    row={'source':str(path),'values':{}}
    for line in path.read_text(encoding='utf-8',errors='replace').splitlines():
        if '=' not in line or line.lstrip().startswith(('#',';')): continue
        key,value=(x.strip() for x in line.split('=',1))
        if key not in ('registry','cache','prefix','strict-ssl','engine-strict','save-exact','store-dir'): continue
        if key=='registry':
            # 注册源可能带凭据或查询参数，只保留协议、主机及公开路径。
            u=urlsplit(value); value=urlunsplit((u.scheme,u.hostname or '',u.path,'',''))
        row['values'][key]=value
    data['npm配置白名单'].append(row)
data['编辑器产品版本']={}
programs=home/'AppData/Local/Programs'
for folder in ('Microsoft VS Code','cursor','CodeBuddy','CodeBuddy CN','Trae CN'):
    for relative in ('resources/app/package.json','resources/app/product.json'):
        path=programs/folder/relative
        if not path.is_file(): continue
        try:
            package=json.loads(path.read_text(encoding='utf-8'))
            data['编辑器产品版本'].setdefault(folder,{})[relative]=package.get('version') or package.get('nameLong')
        except Exception: pass
data['编辑器扩展目录']=[]
for editor,extensions in [('VSCode',home/'.vscode/extensions'),('Cursor',home/'.cursor/extensions')]:
    for path in extensions.glob('*/package.json'):
        try:
            p=json.loads(path.read_text(encoding='utf-8'))
            data['编辑器扩展目录'].append({'editor':editor,'id':str(p.get('publisher'))+'.'+str(p.get('name')),'version':p.get('version'),'目录':path.parent.name})
        except Exception: pass
data['编辑器设置白名单']={}
allowed={'editor.tabSize','editor.formatOnSave','editor.defaultFormatter','files.eol','files.encoding','files.autoSave','workbench.colorTheme','workbench.iconTheme','terminal.integrated.defaultProfile.windows','eslint.validate','prettier.singleQuote','prettier.semi','editor.codeActionsOnSave','typescript.tsdk','vue.server.hybridMode'}
for editor,path in [('VSCode',home/'AppData/Roaming/Code/User/settings.json'),('Cursor',home/'AppData/Roaming/Cursor/User/settings.json')]:
    if not path.is_file(): continue
    text=path.read_text(encoding='utf-8',errors='replace')
    rows=[]
    # JSONC可能含注释与语言块；保存白名单行作观察，不冒充完全解析后的有效值。
    for line in text.splitlines():
        m=re.match(r'\s*"([^"]+)"\s*:\s*(.*)',line)
        if m and m[1] in allowed:
            value=m[2].strip().rstrip(',')
            if re.fullmatch(r'"[^"\n]*"|true|false|\d+',value): rows.append({'key':m[1],'value_literal':value})
    data['编辑器设置白名单'][editor]={'source':str(path),'观察值':rows,'说明':'按行取值，语言覆盖与Profile的优先级需在编辑器重新确认。'}
codex_home=Path(os.environ.get('CODEX_HOME',str(home/'.codex')))
config=codex_home/'config.toml'
data['Codex配置白名单']={'config_exists':config.exists()}
if config.exists():
    try:
        p=tomllib.loads(config.read_text(encoding='utf-8'))
        for key in ('model','model_provider','model_reasoning_effort','approval_policy','sandbox_mode','personality'):
            if key in p: data['Codex配置白名单'][key]=p[key]
        data['Codex配置白名单']['MCP名称']=list(p.get('mcp_servers',{}))
        data['Codex配置白名单']['自定义Provider名称']=list(p.get('model_providers',{}))
    except Exception: data['errors'].append('Codex配置不可解析，未保存原文')
data['项目环境']=[]
if args.projects:
    for row in json.loads(args.projects.read_text(encoding='utf-8-sig')):
        path=Path(row.get('path','')) if row.get('path') else None
        result={'id':row.get('id') or row.get('label'),'path':str(path) if path else None,'state':'未恢复'}
        if path and path.is_dir():
            result['state']='已读取'; result['package_json']=None
            pkg=path/'package.json'
            if pkg.is_file():
                p=json.loads(pkg.read_text(encoding='utf-8-sig'))
                result['package_json']={k:p.get(k) for k in ('name','engines','packageManager','scripts')}
                result['核心依赖']={k:v for k,v in (p.get('dependencies',{})|p.get('devDependencies',{})).items() if k in ('vue','vite','pinia','typescript','webpack','@vue/cli-service','@playwright/test','vitest','element-plus','vant','echarts','@dcloudio/uni-app','@dcloudio/uni-components','@dcloudio/vite-plugin-uni')}
            result['锁文件']=[]
            for name in ('package-lock.json','pnpm-lock.yaml','yarn.lock'):
                lock=path/name
                if not lock.is_file(): continue
                text=lock.read_text(encoding='utf-8',errors='replace')
                m=re.search(r'(?:"lockfileVersion"\s*:\s*|^lockfileVersion:\s*)[\'"]?([\d.]+)',text,re.M)
                result['锁文件'].append({'name':name,'lockfileVersion':m[1] if m else None})
            result['版本约定']={}
            for name in ('.nvmrc','.node-version'):
                version_file=path/name
                if version_file.is_file(): result['版本约定'][name]=version_file.read_text(encoding='utf-8').strip()[:100]
        data['项目环境'].append(result)
args.report.parent.mkdir(parents=True,exist_ok=True)
args.report.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'报告':str(args.report),'软件条数':len(data['软件注册表']),'扩展目录条数':len(data['编辑器扩展目录']),'项目数':len(data['项目环境']),'errors':data['errors']},ensure_ascii=False))
