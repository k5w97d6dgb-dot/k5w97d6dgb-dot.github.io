#!/usr/bin/env python3
"""`tools_sync.py` 마커 검사·README 생성·경로 매핑 단위 테스트 + 불변식 종료코드 판정.

외부 의존성 없이 표준 라이브러리 unittest 로만 돌린다.

종료코드 판정 (`check_invariants.py` 서브프로세스)
  - 0        → 통과
  - 78       → 건너뜀(EX_CONFIG: 개인정보 패턴 파일 `.privacy_patterns.local.json` 누락).
               공개 허브 저장소 클론처럼 패턴 파일이 없는 실행에서 나온다. **실패로 세지 않는다.**
  - 그 외    → 실패
  요약 줄에 `통과 / 건너뜀 / 실패` 를 따로 표기한다.

실행:
  python3 test_tools_sync.py                  # 요약 줄까지 출력 (워크스페이스 projects/hub/ 또는 공개 저장소 루트에서)
  python3 -m unittest test_tools_sync -v      # unittest 기본 러너로 (요약 줄 없음)
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import tools_sync as T

CHECK_INVARIANTS = Path(__file__).resolve().parent / "check_invariants.py"


class MarkerProblemsTest(unittest.TestCase):
    """마커 규칙: START/END 각 1개, START 가 END 보다 앞."""

    def test_ok_single_pair(self):
        text = f"앞\n{T.START}\n- `a`\n{T.END}\n뒤"
        self.assertEqual(T.marker_problems(text), [])

    def test_missing_both(self):
        problems = T.marker_problems("마커가 하나도 없는 README")
        self.assertEqual(len(problems), 2)  # START 없음 + END 없음
        self.assertTrue(any("START" in p for p in problems))
        self.assertTrue(any("END" in p for p in problems))

    def test_duplicate_start(self):
        text = f"{T.START}\n본문\n{T.END}\n{T.START}\n중복\n{T.END}"
        problems = T.marker_problems(text)
        self.assertTrue(any("START 마커 중복" in p for p in problems), problems)

    def test_duplicate_end(self):
        text = f"{T.START}\n본문\n{T.END}\n또\n{T.END}"
        problems = T.marker_problems(text)
        self.assertTrue(any("END 마커 중복" in p for p in problems), problems)

    def test_end_before_start(self):
        text = f"{T.END}\n본문\n{T.START}"
        problems = T.marker_problems(text)
        self.assertTrue(any("앞에 있음" in p for p in problems), problems)


class DetectRootTest(unittest.TestCase):
    """경로 매핑: 워크스페이스 projects/hub/ ↔ 공개 허브 저장소 루트."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()

    def tearDown(self):
        self.tmp.cleanup()

    def _touch(self, rel):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x", encoding="utf-8")
        return path

    def test_workspace_layout(self):
        self._touch("projects/hub/index.html")
        self.assertEqual(T.detect_root([self.root]), (self.root / "projects", "workspace"))

    def test_hub_repo_root_layout(self):
        for name in ("index.html", "sitemap.xml", "README.md"):
            self._touch(name)
        self.assertEqual(T.detect_root([self.root]), (self.root, "hub"))

    def test_nothing_found(self):
        self.assertEqual(T.detect_root([self.root]), (None, None))

    def test_readme_targets_by_mode(self):
        self.assertEqual([rel for rel, _ in T.readme_targets("hub")], ["README.md"])
        self.assertEqual([rel for rel, _ in T.readme_targets("workspace")],
                         ["hub/README.md", "profile/README.md"])


class SyncReadmeTest(unittest.TestCase):
    """sync_readme 는 마커 위반 시 exit 1(SystemExit), 정상이면 N 목록을 채운다."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.patch = mock.patch.object(T, "ROOT", self.root)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def _write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_duplicate_start_exits(self):
        self._write("README.md", f"{T.START}\na\n{T.END}\n{T.START}\nb\n{T.END}\n")
        with self.assertRaises(SystemExit) as ctx:
            T.sync_readme("README.md", T.render_list)
        message = str(ctx.exception.code)
        self.assertIn("START 마커 중복", message)
        self.assertEqual(ctx.exception.code if isinstance(ctx.exception.code, int) else 1, 1)

    def test_end_before_start_exits(self):
        self._write("README.md", f"{T.END}\n내용\n{T.START}\n")
        with self.assertRaises(SystemExit) as ctx:
            T.sync_readme("README.md", T.render_list)
        self.assertIn("앞에 있음", str(ctx.exception.code))

    def test_missing_marker_exits(self):
        self._write("README.md", "마커 없는 README\n")
        with self.assertRaises(SystemExit):
            T.sync_readme("README.md", T.render_list)

    def test_generates_list_with_n_and_is_idempotent(self):
        path = self._write("README.md", f"# 제목\n\n{T.START}\n낡은 목록\n{T.END}\n")
        self.assertTrue(T.sync_readme("README.md", T.render_list))
        text = path.read_text(encoding="utf-8")
        self.assertIn(f"무료 웹 툴 {len(T.TOOLS)}개", text)
        for tool in T.TOOLS:
            self.assertIn(f"`{tool['slug']}`", text)
        # 두 번째 실행은 변경 0건 (멱등)
        self.assertFalse(T.sync_readme("README.md", T.render_list))

    def test_check_mode_does_not_write(self):
        original = f"# 제목\n\n{T.START}\n낡은 목록\n{T.END}\n"
        path = self._write("README.md", original)
        self.assertTrue(T.sync_readme("README.md", T.render_list, check=True))
        self.assertEqual(path.read_text(encoding="utf-8"), original)


class RenderListCountTest(unittest.TestCase):
    """도구 개수 문구는 TOOLS 길이를 따라 자동으로 바뀐다 (수기 숫자 없음)."""

    def test_count_follows_tools_length(self):
        self.assertIn(f"무료 웹 툴 {len(T.TOOLS)}개", T.render_list())
        fake = T.TOOLS + [{"slug": "fake-tool", "hub": "가짜 도구"}]
        with mock.patch.object(T, "TOOLS", fake):
            rendered = T.render_list()
        self.assertIn(f"무료 웹 툴 {len(fake)}개", rendered)
        self.assertIn("`fake-tool`", rendered)

    def test_hub_readme_has_no_hardcoded_count_outside_markers(self):
        """마커 밖 본문에 '10개 도구' 같은 수기 숫자가 남아 있지 않은지."""
        readme = (Path(__file__).resolve().parent / "README.md").read_text(encoding="utf-8")
        outside = readme
        while T.START in outside and T.END in outside:
            start = outside.index(T.START)
            end = outside.index(T.END) + len(T.END)
            outside = outside[:start] + outside[end:]
        self.assertNotIn(f"{len(T.TOOLS)}개 도구", outside)
        self.assertNotIn(f"{len(T.TOOLS)}개 도구", readme.split(T.START)[0])


class CheckInvariantsExitCodeTest(unittest.TestCase):
    """check_invariants.py 종료코드 판정: 0 통과 · 78 건너뜀(EX_CONFIG) · 그 외 실패.

    78 은 '개인정보 패턴 파일 누락' 한 갈래다(공개 저장소 클론에는 로컬 전용 패턴 파일이 없다).
    건너뜀으로 분리해 **실패로 세지 않는다** — 요약 줄의 `건너뜀` 에만 잡히게 한다.
    """

    def test_exit_code(self):
        proc = subprocess.run(
            [sys.executable, str(CHECK_INVARIANTS)],
            cwd=str(CHECK_INVARIANTS.parent),
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0:
            return
        if proc.returncode == 78:
            self.skipTest(
                "check_invariants.py exit 78 (EX_CONFIG: 개인정보 패턴 파일 누락) — 건너뜀으로 분류(실패 아님)"
            )
        self.fail(
            f"check_invariants.py exit {proc.returncode} — 실패\n"
            f"stdout(끝): {proc.stdout[-600:]}\nstderr(끝): {proc.stderr[-300:]}"
        )


def main():
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    skipped = len(result.skipped)
    failed = len(result.failures) + len(result.errors)
    passed = result.testsRun - skipped - failed
    print(f"\n요약: 통과 {passed} / 건너뜀 {skipped} / 실패 {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
