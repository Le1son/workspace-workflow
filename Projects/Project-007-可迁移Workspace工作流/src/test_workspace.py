"""只在维护项目work中的独立副本测试，不访问业务仓库或网络。"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

MAINTENANCE = Path(__file__).resolve().parents[1]
ROOT = MAINTENANCE.parents[1]
RELP = MAINTENANCE.relative_to(ROOT)
WORK = MAINTENANCE / "work"


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        # 每次保留独立测试证据；只复制发行白名单，避免递归复制本身的work目录。
        WORK.mkdir(exist_ok=True)
        self.fixture = Path(tempfile.mkdtemp(prefix="workflow-test-", dir=WORK)).resolve()
        if WORK.resolve() not in self.fixture.parents:
            raise RuntimeError("测试目录必须留在本项目work")
        self.root = self.fixture / "Workspace"
        rows = json.loads((MAINTENANCE / "assets/发行文件清单.json").read_text(encoding="utf-8"))
        for relative in rows:
            dest = self.root / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative, dest)
        self.git_env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        templates = self.fixture / "empty-git-templates"
        templates.mkdir()
        # 禁用用户/系统Git配置及模板，防止测试触发既有签名、钩子或额外动作。
        self.git_env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=str(self.fixture / "no-global.config"),
                            GIT_TEMPLATE_DIR=str(templates), GIT_OPTIONAL_LOCKS="0")
        self.tool = self.root / RELP / "src/workspace.py"
        self.assets = self.root / RELP / "assets"
        self.out = self.root / RELP / "outputs"

    def run_tool(self, *args):
        # 用新路径与空用户配置执行子进程；保留PATH只为本地Git检查，不访问远端。
        env = dict(self.git_env, USERPROFILE=str(self.fixture / "empty-user"),
                   CODEX_HOME=str(self.fixture / "empty-codex"), PYTHONIOENCODING="utf-8")
        return subprocess.run([sys.executable, str(self.tool), *args], cwd=self.fixture, env=env,
                              capture_output=True, encoding="utf-8", timeout=30)

    def test_moved_workspace_and_empty_account(self):
        result = self.run_tool("check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["result"], "通过")

    def test_init_preserves_existing_config(self):
        self.assertEqual(self.run_tool("init").returncode, 0)
        local = self.assets / "workspace.local.json"
        local.write_text('{"version":1,"projects":[],"marker":"keep"}', encoding="utf-8")
        result = self.run_tool("init")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(local.read_text(encoding="utf-8"))["marker"], "keep")

    def test_new_requires_read_and_rejects_escape(self):
        for args in [("new", "示例", "--goal", "测试"),
                     ("new", "../escape", "--goal", "测试", "--rules-read"),
                     ("new", "CON", "--goal", "测试", "--rules-read")]:
            result = self.run_tool(*args)
            self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root / "Projects/Project-008-示例").exists())

    def test_number_reservation_and_scaffold(self):
        result = self.run_tool("new", "示例", "--goal", "测试", "--rules-read")
        self.assertEqual(result.returncode, 0, result.stderr)
        created = self.root / "Projects/Project-008-示例"
        for relative in ["README.md", "AGENTS.md", "docs/HANDOFF.md", "src", "assets", "outputs", "work"]:
            self.assertTrue((created / relative).exists(), relative)
        archived = self.root / "Projects/Archived-example"
        # 移动前核实两端都是本次生成的测试目录，绝不搬真实用户项目。
        self.assertIn(self.root, created.resolve().parents)
        self.assertIn(self.root, archived.resolve().parents)
        created.rename(archived)
        next_result = self.run_tool("new", "另一个", "--goal", "测试", "--rules-read")
        self.assertEqual(next_result.returncode, 0, next_result.stderr)
        self.assertEqual(json.loads(next_result.stdout)["project"], "Project-009-另一个")

    def test_creation_lock_is_not_removed(self):
        lock = self.assets / ".project-create.lock"
        lock.write_text("another operation", encoding="utf-8")
        result = self.run_tool("new", "冲突", "--goal", "测试", "--rules-read")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(lock.read_text(encoding="utf-8"), "another operation")

    def test_inspect_states_without_git_changes(self):
        if not shutil.which("git"):
            self.skipTest("Git未安装，仅跳过Git场景")
        # 在克隆目录内运行时，阻止 Git 越过测试目录找到外层真实仓库。
        self.git_env["GIT_CEILING_DIRECTORIES"] = str(self.fixture)
        nongit = self.fixture / "nongit"
        empty_git = self.fixture / "empty-git"
        valid = self.fixture / "valid-git"
        for path in [nongit, empty_git, valid]:
            path.mkdir()
        for path in [empty_git, valid]:
            subprocess.run(["git", "init", str(path)], check=True, capture_output=True, env=self.git_env)
        (valid / "tracked.txt").write_text("fixture", encoding="utf-8")
        subprocess.run(["git", "-C", str(valid), "add", "tracked.txt"], check=True, capture_output=True, env=self.git_env)
        subprocess.run(["git", "-C", str(valid), "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                        "commit", "-m", "fixture"], check=True, capture_output=True, env=self.git_env)
        (valid / "untracked.txt").write_text("preserve", encoding="utf-8")
        before = subprocess.run(["git", "--no-optional-locks", "-C", str(valid), "status", "--porcelain=v1"],
                                check=True, capture_output=True, env=self.git_env).stdout
        rows = [{"id": "blank", "path": ""}, {"id": "missing", "path": str(self.fixture / "missing")},
                {"id": "relative", "path": "relative"}, {"id": "nongit", "path": str(nongit)},
                {"id": "emptygit", "path": str(empty_git)}, {"id": "valid", "path": str(valid)}]
        (self.assets / "workspace.local.json").write_text(json.dumps({"projects": rows}), encoding="utf-8")
        result = self.run_tool("inspect")
        self.assertEqual(result.returncode, 0, result.stderr)
        states = {r["id"]: r["state"] for r in json.loads(result.stdout)["结果"]}
        self.assertEqual(states["blank"], "未恢复")
        self.assertEqual(states["relative"], "需要本系统绝对路径")
        self.assertEqual(states["missing"], "路径不存在")
        self.assertEqual(states["valid"], "已读取")
        self.assertNotEqual(states["nongit"], "已读取")
        self.assertNotEqual(states["emptygit"], "已读取")
        after = subprocess.run(["git", "--no-optional-locks", "-C", str(valid), "status", "--porcelain=v1"],
                               check=True, capture_output=True, env=self.git_env).stdout
        self.assertEqual(before, after)

    def test_duplicate_project_ids_rejected(self):
        (self.assets / "workspace.local.json").write_text(
            '{"projects":[{"id":"same","path":""},{"id":"same","path":""}]}', encoding="utf-8")
        self.assertNotEqual(self.run_tool("inspect").returncode, 0)

    def test_release_path_escape_rejected(self):
        manifest = self.assets / "发行文件清单.json"
        rows = json.loads(manifest.read_text(encoding="utf-8")) + ["../outside.txt"]
        manifest.write_text(json.dumps(rows), encoding="utf-8")
        self.assertNotEqual(self.run_tool("check").returncode, 0)

    def test_secret_blocked_without_printing_value(self):
        secret = "ghp_" + "x" * 36
        (self.root / "README.md").write_text(secret, encoding="utf-8")
        result = self.run_tool("check")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn(secret, result.stdout + result.stderr)
        self.assertNotEqual(self.run_tool("pack").returncode, 0)

    def test_broken_local_link_rejected(self):
        (self.root / "README.md").write_text("[missing](no-such-file.md)", encoding="utf-8")
        self.assertNotEqual(self.run_tool("check").returncode, 0)

    def test_pack_contains_only_release_and_valid_hashes(self):
        self.assertEqual(self.run_tool("init").returncode, 0)
        private = self.root / "Projects/Project-008-Private"
        private.mkdir()
        (private / "notes.txt").write_text("private fixture", encoding="utf-8")
        result = self.run_tool("pack")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        package = Path(data["zip"])
        self.assertEqual(hashlib.sha256(package.read_bytes()).hexdigest(), data["sha256"])
        with zipfile.ZipFile(package) as archive:
            self.assertIsNone(archive.testzip())
            names = archive.namelist()
            self.assertFalse(any("workspace.local.json" in n or "Project-008-Private" in n for n in names))
            hashes = json.loads(archive.read("Workspace/" + RELP.as_posix() + "/assets/发行哈希清单.json"))
            for row in hashes:
                self.assertEqual(hashlib.sha256(archive.read("Workspace/" + row["path"])).hexdigest(), row["sha256"])

    def test_gitignore_blocks_local_business_and_secrets(self):
        if not shutil.which("git"):
            self.skipTest("Git未安装，仅跳过忽略规则检查")
        subprocess.run(["git", "init", str(self.root)], check=True, capture_output=True, env=self.git_env)
        for relative in [(RELP / "assets/workspace.local.json").as_posix(),
                         (RELP / "outputs/report.json").as_posix(), "Projects/Project-008-Private/notes.txt",
                         "Projects/Project-008-Private/.env.local"]:
            result = subprocess.run(["git", "-C", str(self.root), "check-ignore", "--no-index", relative], capture_output=True, env=self.git_env)
            self.assertEqual(result.returncode, 0, relative)
        allowed = subprocess.run(["git", "-C", str(self.root), "check-ignore", "--no-index",
                                  (RELP / "src/workspace.py").as_posix()], capture_output=True, env=self.git_env)
        self.assertEqual(allowed.returncode, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
