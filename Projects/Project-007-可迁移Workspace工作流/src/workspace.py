"""可迁移工作台工具：只做明确的本地操作，不安装、联网或推送。"""
import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

MAINTENANCE = Path(__file__).resolve().parents[1]
ROOT = MAINTENANCE.parents[1]
ASSETS = MAINTENANCE / "assets"
OUT = MAINTENANCE / "outputs"
LOCAL = ASSETS / "workspace.local.json"
INDEX = ASSETS / "项目编号登记.json"
RELEASE = ASSETS / "发行文件清单.json"


def write_json(path, data, overwrite=True):
    """多个命令共用写入边界；首次配置不能覆盖，报告和编号用同目录原子替换。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if not overwrite:
        with path.open("x", encoding="utf-8", newline="\n") as f:
            f.write(text)
        return
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                         dir=path.parent, delete=False) as f:
            temp_path = Path(f.name)
            f.write(text)
        temp_path.replace(path)
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()


def release_files():
    """check与pack共用发行白名单，不读取其外的业务文件或本机映射。"""
    rows = json.loads(RELEASE.read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list) or not rows or any(not isinstance(r, str) for r in rows):
        raise ValueError("发行文件清单必须是非空字符串列表")
    if len(set(rows)) != len(rows):
        raise ValueError("发行文件清单不可有重复路径")
    files = []
    errors = []
    secret = re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|sk-(?:proj-)?[A-Za-z0-9_-]{32,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")
    old_home = re.compile(r"(?i)[A-Z]:[\\/]Users[\\/][^\\/\s]+")
    blocked = {"workspace.local.json", ".npmrc", "auth.json", "credentials.json", "id_rsa", "id_ed25519"}
    for relative in rows:
        # Git/ZIP均使用正斜线；拒绝跨盘符、上级跳转和符号链接以限制发行边界。
        parts = PurePosixPath(relative).parts
        if not parts or relative.startswith("/") or "\\" in relative or ":" in relative or ".." in parts:
            errors.append(relative + "：发行路径越界或格式错误")
            continue
        path = ROOT / relative
        if path.name.casefold() in blocked or path.name.casefold().startswith(".env") or path.suffix.lower() in {".pem", ".key", ".p12", ".zip"}:
            errors.append(relative + "：不允许发行机器配置或凭据文件")
            continue
        if any(p.is_symlink() for p in [path, *path.parents] if p != ROOT and ROOT in p.parents):
            errors.append(relative + "：不允许符号链接发行")
            continue
        if ROOT not in path.resolve().parents or not path.is_file():
            errors.append(relative + "：缺失或实际路径越界")
            continue
        try:
            raw = path.read_bytes()
            text = raw.decode("utf-8-sig")
        except (OSError, UnicodeError):
            errors.append(relative + "：不是可读UTF-8发行文本")
            continue
        if secret.search(text) or old_home.search(text):
            # 只报告文件名，不能把疑似凭据值打印进日志。
            errors.append(relative + "：含明显凭据模式或旧用户目录")
        if path.suffix == ".py":
            try:
                ast.parse(text, filename=relative)
            except SyntaxError:
                errors.append(relative + "：Python语法错误")
        if path.suffix == ".md":
            for dest in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
                dest = dest.strip("<>").split("#")[0]
                if not dest or re.match(r"[A-Za-z][A-Za-z0-9+.-]*:", dest):
                    continue
                linked = (path.parent / unquote(dest)).resolve()
                if ROOT not in linked.parents or not linked.exists():
                    errors.append(relative + "：不可用本地链接")
        files.append((relative, raw))
    if errors:
        raise ValueError("\n".join(errors))
    return files


parser = argparse.ArgumentParser(description=__doc__)
subs = parser.add_subparsers(dest="command", required=True)
subs.add_parser("init", help="首次生成本地项目映射，已有文件不覆盖")
check = subs.add_parser("check", help="只检查发行白名单")
check.add_argument("--report", type=Path, help="可选，报告只能放本维护项目outputs")
new = subs.add_parser("new", help="已读规则后创建下一个Project编号")
new.add_argument("name")
new.add_argument("--goal", required=True)
new.add_argument("--rules-read", action="store_true")
subs.add_parser("inspect", help="只读检查明确填写的本地Git路径")
subs.add_parser("pack", help="只打包白名单文本并附SHA256清单")
args = parser.parse_args()

try:
    if args.command == "init":
        try:
            write_json(LOCAL, {"version": 1, "projects": []}, overwrite=False)
            print(json.dumps({"result": "已创建本地映射", "path": str(LOCAL)}, ensure_ascii=False))
        except FileExistsError:
            print(json.dumps({"result": "保留已有本地映射", "path": str(LOCAL)}, ensure_ascii=False))

    elif args.command == "check":
        files = release_files()
        report = {"result": "通过", "files": len(files), "network_actions": False}
        if args.report is not None:
            report_path = args.report.resolve()
            if OUT.resolve() not in report_path.parents:
                raise ValueError("报告必须在本维护项目outputs内")
            write_json(report_path, report)
        print(json.dumps(report, ensure_ascii=False))

    elif args.command == "new":
        if not args.rules_read:
            raise ValueError("先读00/01/02并确认，再加--rules-read")
        if (ROOT / "Projects").is_symlink():
            raise ValueError("Projects不能是符号链接，避免在工作台外创建")
        name = args.name
        if (not name.strip() or name != name.strip() or name.endswith(".")
                or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
                or re.match(r"(?i)^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)", name)):
            raise ValueError("项目名称不能为空或含跨平台不支持的字符/保留名")
        # 创建与编号登记共用独占锁，避免两个进程同时分配一个编号；不删未知锁。
        lock = ASSETS / ".project-create.lock"
        try:
            lock_fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            raise ValueError("已有项目创建锁，请确认其他创建操作完成后重试")
        try:
            os.close(lock_fd)
            ledger = json.loads(INDEX.read_text(encoding="utf-8-sig"))
            reserved = ledger.get("reserved")
            if not isinstance(reserved, list) or any(type(n) is not int or n < 1 for n in reserved):
                raise ValueError("编号登记格式无效")
            present = []
            for folder in (ROOT / "Projects").iterdir():
                match = re.match(r"^Project-(\d{3})-", folder.name)
                if folder.is_dir() and match:
                    present.append(int(match[1]))
            number = max([0, *reserved, *present]) + 1
            if number > 999:
                raise ValueError("已达到三位项目编号上限，需要人工调整命名规则")
            project = ROOT / "Projects" / f"Project-{number:03d}-{name}"
            project.mkdir(exist_ok=False)
            for child in ("docs", "src", "assets", "outputs", "work"):
                (project / child).mkdir()
            readme = (ASSETS / "templates/README.md").read_text(encoding="utf-8")
            readme = readme.replace("Project-NNN-项目名称", project.name).replace("YYYY-MM-DD", datetime.now().date().isoformat())
            readme += "\n本次目标：" + args.goal + "\n"
            (project / "README.md").write_text(readme, encoding="utf-8")
            (project / "docs/HANDOFF.md").write_text((ASSETS / "templates/HANDOFF.md").read_text(encoding="utf-8"), encoding="utf-8")
            # 独立业务仓库可能不继承工作台父级AGENTS，因此给新项目明确的入口提示。
            guidance = "# 项目接手入口\n\n先完整阅读本项目README、docs/HANDOFF.md和当前仓库规则。工作台入口是 ../../00-全局工作台.md；若应用将本目录设为独立Git根，请显式读取该入口及00—03规范，不假定自动继承父目录。\n\n中文、小步最小修改，保留无关工作和TODO，分层报告验证。\n"
            (project / "AGENTS.md").write_text(guidance, encoding="utf-8")
            ledger["reserved"] = sorted(set([*reserved, *present, number]))
            write_json(INDEX, ledger)
            print(json.dumps({"result": "已创建", "project": project.name, "path": str(project),
                              "提醒": "编号登记已更新；新业务目录默认不上传"}, ensure_ascii=False))
        finally:
            lock.unlink()

    elif args.command == "inspect":
        config = json.loads(LOCAL.read_text(encoding="utf-8-sig"))
        rows = config.get("projects")
        if (not isinstance(rows, list) or any(not isinstance(r, dict) or not isinstance(r.get("id"), str)
                                             or not r["id"].strip() or not isinstance(r.get("path", ""), str) for r in rows)
                or len({r["id"] for r in rows}) != len(rows)):
            raise ValueError("projects必须是ID唯一、path为字符串的对象列表")
        results = []
        env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
        for row in rows:
            result = {"id": row["id"], "name": row.get("name", ""), "path": row.get("path", "")}
            path = Path(result["path"]) if result["path"] else None
            if path is None:
                result["state"] = "未恢复"
            elif not path.is_absolute():
                result["state"] = "需要本系统绝对路径"
            elif not path.is_dir():
                result["state"] = "路径不存在"
            else:
                result["state"] = "已读取"
                for key, command in [("top", ["rev-parse", "--show-toplevel"]), ("branch", ["branch", "--show-current"]),
                                     ("head", ["rev-parse", "HEAD"]), ("status", ["status", "--porcelain=v1"])]:
                    try:
                        proc = subprocess.run(["git", "--no-optional-locks", "-C", str(path), *command],
                                              env=env, capture_output=True, encoding="utf-8", errors="replace", timeout=10)
                    except (OSError, subprocess.TimeoutExpired):
                        result["state"] = "Git不可用或超时"
                        break
                    if proc.returncode:
                        result["state"] = "非Git仓库或Git/HEAD检查失败"
                        result[key] = {"exit_code": proc.returncode}
                        break
                    result[key] = proc.stdout.strip()
                if result.get("head") and not result.get("branch"):
                    result["branch"] = "detached"
                if isinstance(result.get("top"), str) and Path(result["top"]).resolve() != path.resolve():
                    result["注意"] = "指定目录属于父仓库，核实应用/Git根关系"
            results.append(result)
        report = {"network_actions": False, "结果": results, "说明": "状态报告，不恢复源码或验收业务"}
        write_json(OUT / "项目现状.json", report)
        print(json.dumps(report, ensure_ascii=False))

    elif args.command == "pack":
        files = release_files()
        OUT.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
        package = OUT / f"Workspace-workflow-{stamp}.zip"
        hashes = [{"path": relative, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
                  for relative, raw in files]
        with zipfile.ZipFile(package, "x", zipfile.ZIP_DEFLATED) as archive:
            for relative, raw in files:
                archive.writestr("Workspace/" + relative, raw)
            internal = MAINTENANCE.relative_to(ROOT).as_posix() + "/assets/发行哈希清单.json"
            archive.writestr("Workspace/" + internal, json.dumps(hashes, ensure_ascii=False, indent=2))
        with zipfile.ZipFile(package) as archive:
            if archive.testzip():
                raise ValueError("ZIP CRC检查失败")
        print(json.dumps({"result": "通过", "zip": str(package), "files": len(files),
                          "sha256": hashlib.sha256(package.read_bytes()).hexdigest(),
                          "private_config_included": False}, ensure_ascii=False))
except (ValueError, OSError, json.JSONDecodeError, zipfile.BadZipFile) as error:
    print(str(error), file=sys.stderr)
    raise SystemExit(1)
