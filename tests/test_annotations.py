import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "annotations.py"

spec = importlib.util.spec_from_file_location("annotations", SCRIPT)
annotations = importlib.util.module_from_spec(spec)
spec.loader.exec_module(annotations)


def test_parse_single_line():
    text = "前文\n<!-- my annotation: 这里改短 -->\n后文\n"
    anns = annotations.parse(text)
    assert len(anns) == 1
    assert anns[0]["instruction"] == "这里改短"
    assert anns[0]["line"] == 2


def test_parse_multiline_and_empty():
    text = "## 节\n<!-- my annotation\n  删掉重复段\n-->\n<!-- my annotation -->\n"
    anns = annotations.parse(text)
    assert len(anns) == 2
    assert anns[0]["instruction"] == "删掉重复段"
    assert anns[0]["heading"] == "## 节"
    assert anns[1]["instruction"] == ""


def test_parse_ignores_code_fence():
    text = "```\n<!-- my annotation: 示例 -->\n```\n<!-- my annotation: 真标注 -->\n"
    anns = annotations.parse(text)
    assert len(anns) == 1
    assert anns[0]["instruction"] == "真标注"


def test_cli_check_exit_codes(tmp_path):
    p = tmp_path / "a.md"
    p.write_text("正文\n<!-- my annotation: 改 -->\n", encoding="utf-8")
    r = subprocess.run([sys.executable, str(SCRIPT), "check", str(p)],
                       capture_output=True, text=True)
    assert r.returncode == 1
    p.write_text("正文\n", encoding="utf-8")
    r = subprocess.run([sys.executable, str(SCRIPT), "check", str(p)],
                       capture_output=True, text=True)
    assert r.returncode == 0
