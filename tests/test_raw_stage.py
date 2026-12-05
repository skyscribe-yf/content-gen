import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "raw_stage.py"

spec = importlib.util.spec_from_file_location("raw_stage", SCRIPT)
raw_stage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(raw_stage)

BODY = "这是一段作者原稿，用来测试 raw.md 的冻结与校验。" * 30


def _draft(tmp_path):
    text = f"---\ntitle: 测试\n---\n<!-- 注释块 -->\n{BODY}\n"
    (tmp_path / "draft.md").write_text(text, encoding="utf-8")
    return text


def test_snapshot_and_verify(tmp_path):
    _draft(tmp_path)
    assert raw_stage.snapshot(tmp_path, force=False, min_cjk=500) == 0
    assert (tmp_path / "raw.md").exists()
    cfg = json.loads((tmp_path / "quality_check.json").read_text(encoding="utf-8"))
    assert cfg["raw_md5"]
    assert raw_stage.verify(tmp_path) == 0

    (tmp_path / "raw.md").write_text("被管线改坏了", encoding="utf-8")
    assert raw_stage.verify(tmp_path) == 1


def test_snapshot_rejects_empty(tmp_path):
    (tmp_path / "draft.md").write_text("---\ntitle: x\n---\n太短\n", encoding="utf-8")
    assert raw_stage.snapshot(tmp_path, force=False, min_cjk=500) == 1
    assert not (tmp_path / "raw.md").exists()


def test_snapshot_refuses_overwrite(tmp_path):
    _draft(tmp_path)
    assert raw_stage.snapshot(tmp_path, force=False, min_cjk=500) == 0
    assert raw_stage.snapshot(tmp_path, force=False, min_cjk=500) == 1
    assert raw_stage.snapshot(tmp_path, force=True, min_cjk=500) == 0
