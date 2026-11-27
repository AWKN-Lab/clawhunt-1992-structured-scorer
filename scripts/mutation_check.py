"""变异自证（mutation check）：证明测试真能抓错，不是摆设。

三相：
  A 相：原样跑 pytest，全过；
  B 相：把 src+tests 拷到仓外临时目录，注入两个单点变异，各跑对应测试，
        预期变红——M1 金额按百位取整（1 分差被抹掉，AC3 测试须失败）、
        M2 critical 恒通过（critical 失败被放过，AC3 测试须失败）；
  C 相：核对原文件 SHA256 未变，再跑一遍原样 pytest，全过。
临时目录在仓外（~/.tmp-1992-mutation），不进 MANIFEST、不依赖 /tmp
余量（本机 /tmp 为 512M tmpfs 且已满）。跑完清理。
用法：.venv/bin/python scripts/mutation_check.py；通过时打印 MUTATION CHECK: PASS。
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.path.abspath(__file__)).parents[1]
TMP = Path.home() / ".tmp-1992-mutation"
PYTHON = sys.executable

MUTATIONS = [
    (
        "M1-money-rounded-to-hundreds",
        "src/field_scorer/normalize.py",
        'def normalize_money_fen(value) -> int | None:\n    """money_fen：整数严格相等，不设容差。非整数返回 None。"""\n    return _strict_int(value)',
        'def normalize_money_fen(value) -> int | None:\n    """money_fen：整数严格相等，不设容差。非整数返回 None。"""\n    v = _strict_int(value)\n    return None if v is None else v // 100 * 100',
        "tests/test_ac3_money_critical.py",
    ),
    (
        "M2-critical-always-pass",
        "src/field_scorer/scorer.py",
        "    result.passed = not result.critical_failures",
        "    result.passed = True",
        "tests/test_ac3_money_critical.py",
    ),
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_pytest(cwd: Path, target: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [PYTHON, "-m", "pytest", "-q", target],
        cwd=str(cwd), capture_output=True, text=True, timeout=120,
    )


def main() -> int:
    watched = [ROOT / "src" / "field_scorer" / "normalize.py",
               ROOT / "src" / "field_scorer" / "scorer.py"]
    before = {str(p.relative_to(ROOT)): sha256(p) for p in watched}

    proc_a = run_pytest(ROOT, "tests/")
    print("A phase (original): exit=%d" % proc_a.returncode)
    print(proc_a.stdout.strip().splitlines()[-1] if proc_a.stdout.strip() else "")
    if proc_a.returncode != 0:
        print(proc_a.stdout + proc_a.stderr)
        print("MUTATION CHECK: FAIL (A phase did not pass)")
        return 1

    if TMP.exists():
        shutil.rmtree(TMP)
    shutil.copytree(ROOT / "src", TMP / "src")
    shutil.copytree(ROOT / "tests", TMP / "tests")

    for name, rel, old, new, test_file in MUTATIONS:
        target = TMP / rel
        text = target.read_text()
        assert old in text, "%s: mutation anchor not found in %s" % (name, rel)
        target.write_text(text.replace(old, new, 1))
        proc_b = run_pytest(TMP, test_file)
        tail = proc_b.stdout.strip().splitlines()[-1] if proc_b.stdout.strip() else ""
        print("B phase %s: exit=%d (%s)" % (name, proc_b.returncode, tail))
        if proc_b.returncode == 0:
            print(proc_b.stdout + proc_b.stderr)
            print("MUTATION CHECK: FAIL (%s did not turn red)" % name)
            shutil.rmtree(TMP, ignore_errors=True)
            return 1

    shutil.rmtree(TMP, ignore_errors=True)
    after = {str(p.relative_to(ROOT)): sha256(p) for p in watched}
    assert before == after, "original files changed during mutation check"
    print("C phase: original files SHA256 unchanged")

    proc_c = run_pytest(ROOT, "tests/")
    print("C phase (original again): exit=%d" % proc_c.returncode)
    if proc_c.returncode != 0:
        print(proc_c.stdout + proc_c.stderr)
        print("MUTATION CHECK: FAIL (C phase did not pass)")
        return 1
    print("MUTATION CHECK: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
