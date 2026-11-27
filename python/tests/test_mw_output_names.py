"""Mw exports must retain every sample in a mixed, multi-file analysis."""

import os
import sys
import tempfile
import unittest
import unicodedata
from pathlib import Path
from unittest.mock import patch

import numpy as np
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

    def test_rst_cutoffs_cover_each_slice_once_and_do_not_renormalize(self):
        (self.data / "bounds.rst").write_text(
            "Sample Name\tRST sample\n<MW_Averages>\nheader1\nheader2\n"
            "Peak1\t100\t100\t100\t100\t100\t100\t1.5\n"
            "</MW_Averages>\n<Slice_Table>\nPeak 1\n"
            "0\t1\t0.10\t3\t1000\t0\n"
            "1\t1\t0.20\t3\t2000\t0\n"
            "2\t1\t0.30\t3\t5000\t0\n"
            "3\t1\t0.15\t3\t10000\t0\n"
            "4\t1\t0.25\t3\t20000\t0\n</Slice_Table>\n",
            encoding="ascii",
        )
        self.analyzer.selectedpos = [2000, 5000, 10000, 20000]
        with patch.object(self.analyzer, "_plot_data", wraps=self.analyzer._plot_data) as plot:
            self.assertEqual({"bounds.png"}, self.run_analysis(["bounds.rst"]))
        percentages = plot.call_args.args[1]
        np.testing.assert_allclose(percentages, [20, 30, 15])
        self.assertEqual(
            [
                ["[2,000, 5,000)", "20.00%"],
                ["[5,000, 10,000)", "30.00%"],
                ["[10,000, 20,000)", "15.00%"],
            ],
            self.analyzer._distribution_rows(percentages),
        )

    def test_excel_boundary_uses_log_coordinate_and_preserves_slice_weights(self):
        threshold = float(np.log10(5000.0))
        pd.DataFrame({
            # Exact text round-trips these exported LogM values through Excel.
            "LogM": ["3", repr(threshold), "5"],
            "resin MMD": [8, 6, 1],
        }).to_excel(self.data / "bounds.xlsx", sheet_name="Data", index=False)
        self.analyzer.selectedpos = [0, 5000, 1000000]
        with patch.object(self.analyzer, "_plot_data", wraps=self.analyzer._plot_data) as plot:
            self.assertEqual({"resin.png"}, self.run_analysis(["bounds.xlsx"]))
        # For the unequal LogM grid, the slice widths are d1, 1.0, d2.
        # The point at the divider belongs to the right irrespective of the
        # rounding direction when transforming LogM to Mw for the plot.
        left = 8 * (threshold - 3)
        right = 6 + (5 - threshold)
        np.testing.assert_allclose(
            plot.call_args.args[1],
            np.array([left, right]) * 100 / (left + right),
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
