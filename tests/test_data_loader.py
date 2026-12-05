"""Tests for loading the retail source tables."""

import shutil
import tempfile
import unittest
from pathlib import Path

from data_loader import RetailData, load_data


class DataLoaderTests(unittest.TestCase):
	def test_loads_all_csv_files_from_a_custom_directory(self) -> None:
		source_dir = Path(__file__).parent.parent / "data"
		file_names = (
			"products.csv",
			"stores.csv",
			"sales.csv",
			"inventory_history.csv",
			"inventory_current.csv",
		)

		with tempfile.TemporaryDirectory() as temporary_directory:
			data_dir = Path(temporary_directory)
			for file_name in file_names:
				shutil.copy2(source_dir / file_name, data_dir / file_name)

			data = load_data(data_dir=data_dir)

		self.assertIsInstance(data, RetailData)
		self.assertEqual(len(data.products), 12)
		self.assertEqual(len(data.stores), 4)
		self.assertEqual(len(data.sales), 60_000)
		self.assertEqual(len(data.inventory_history), 60_000)
		self.assertEqual(len(data.inventory_current), 48)


if __name__ == "__main__":
	unittest.main()
