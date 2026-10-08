"""Mw exports must retain every sample in a mixed, multi-file analysis."""

import os
import sys
import tempfile
import unittest
import unicodedata
from pathlib import Path
from unittest.mock import patch

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Importing the legacy logger must not create files in the checkout.
with patch.dict(os.environ, {"POLYANALYZER_DISABLE_FILE_LOG": "1"}):
    from analyzer import mw


class MwOutputNameTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data = self.root / "data"
        self.data.mkdir()
        with patch.object(mw, "get_install_dir", return_value=str(self.root)):
            self.analyzer = mw.MolecularWeightAnalyzer(str(self.data), draw_table=False)

    def workbook(self, filename, names, *, reverse=False):
        columns = {}
        for index, name in enumerate(names):
            # Unique Excel headers are paired with the nearest LogM column.
            columns[f"LogM.{index}"] = [4.0, 5.0, 6.0]
            columns[f"{name} MMD"] = [0.6, 0.3, 0.1] if reverse else [0.1, 0.3, 0.6]
        frame = pd.DataFrame(columns)
        frame.columns = ["LogM" if col.startswith("LogM.") else col for col in frame.columns]
        frame.to_excel(self.data / filename, sheet_name="Data", index=False)

    def run_analysis(self, files):
        self.analyzer.selected_file = files
        self.assertTrue(self.analyzer.run())
        outputs = list((self.root / "Mw_output").glob("*.png"))
        for output in outputs:
            self.assertTrue(output.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
        return {output.name for output in outputs}

    def test_dotted_sample_names_are_preserved(self):
        self.workbook("batch.xlsx", ["sample.1", "sample.2"])
        self.assertEqual(
            {"sample.1.png", "sample.2.png"}, self.run_analysis(["batch.xlsx"])
        )

    def test_sanitized_names_and_existing_suffixes_do_not_collide(self):
        self.workbook("batch.xlsx", ["A/B", "A:B", "A_B__2"])
        names = self.run_analysis(["batch.xlsx"])
        self.assertEqual(3, len(names))
        self.assertIn("A_B.png", names)
        self.assertTrue(all(not any(c in name for c in '<>:"/\\|?*') for name in names))

    def test_same_sample_in_different_workbooks_keeps_both_figures(self):
        self.workbook("first.xlsx", ["same"])
        self.workbook("second.xlsx", ["same"], reverse=True)
        self.assertEqual(
            {"same.png", "same__2.png"},
            self.run_analysis(["first.xlsx", "second.xlsx"]),
        )
        output = self.root / "Mw_output"
        self.assertNotEqual((output / "same.png").read_bytes(), (output / "same__2.png").read_bytes())

    def test_names_are_unique_on_case_insensitive_and_normalizing_filesystems(self):
        self.workbook("batch.xlsx", ["Case", "case", "caf\u00e9", "cafe\u0301"])
        names = self.run_analysis(["batch.xlsx"])
        self.assertEqual(4, len(names))
        keys = {unicodedata.normalize("NFC", name).casefold() for name in names}
        self.assertEqual(4, len(keys))

    def test_trailing_dots_and_spaces_do_not_collide_on_windows(self):
        self.workbook("batch.xlsx", ["sample .", "sample"])
        self.assertEqual(
            {"sample.png", "sample__2.png"}, self.run_analysis(["batch.xlsx"])
        )

    def test_rst_and_excel_outputs_share_one_collision_namespace(self):
        self.workbook("batch.xlsx", ["same"])
        (self.data / "same.rst").write_text(
            "Sample Name\tRST sample\n<MW_Averages>\nheader1\nheader2\n"
            "Peak1\t100\t100\t100\t100\t100\t100\t1.5\n"
            "</MW_Averages>\n<Slice_Table>\nPeak 1\n"
            "0\t1\t0.1\t3\t10000\t0\n"
            "1\t1\t0.3\t3\t100000\t0\n"
            "2\t1\t0.6\t3\t1000000\t0\n</Slice_Table>\n",
            encoding="ascii",
        )
        self.assertEqual(
            {"same.png", "same__2.png"}, self.run_analysis(["same.rst", "batch.xlsx"])
        )

    def test_rerun_reuses_names_and_preserves_unrelated_outputs(self):
        self.workbook("batch.xlsx", ["A/B", "A:B"])
        expected = {"A_B.png", "A_B__2.png"}
        self.assertEqual(expected, self.run_analysis(["batch.xlsx"]))
        unrelated = self.root / "Mw_output" / "keep.txt"
        unrelated.write_text("keep", encoding="utf-8")
        self.assertEqual(expected, self.run_analysis(["batch.xlsx"]))
        self.assertEqual("keep", unrelated.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
