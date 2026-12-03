from unittest.mock import patch
import io
import unittest
from tempfile import TemporaryDirectory

from pystats19.read import list_files, load
from pystats19.utils import get_url


PREFIX = "dft-road-casualty-statistics-"
TABLES = ("collision", "vehicle", "casualty")


class FinalReleaseTests(unittest.TestCase):
    def test_final_annual_files_are_listed_by_year_and_table(self):
        for year in (2023, 2024, 2025):
            for table in TABLES:
                with self.subTest(year=year, table=table):
                    filename = f"{PREFIX}{table}-{year}.csv"
                    self.assertIn(filename, list_files(year=year))
                    matches = list_files(year=year, table=table)
                    self.assertIn(filename, matches)
                    self.assertNotIn(f"{PREFIX}{table}-{year - 1}.csv", matches)
                    self.assertTrue(all(name.startswith(f"{PREFIX}{table}-") for name in matches))

    def test_current_coverage_of_rolling_files(self):
        for table in TABLES:
            with self.subTest(table=table):
                full = f"{PREFIX}{table}-1979-latest-published-year.csv"
                last_five = f"{PREFIX}{table}-last-5-years.csv"
                for year in (2021, 2022, 2023, 2024, 2025):
                    self.assertIn(full, list_files(year=year, table=table))
                    self.assertIn(last_five, list_files(year=year, table=table))
                self.assertIn(full, list_files(year=2020, table=table))
                self.assertIn(f"{PREFIX}{table}-2020.csv", list_files(year=2020, table=table))
                self.assertNotIn(last_five, list_files(year=2020, table=table))

    def test_provisional_2026_does_not_appear_as_final_data(self):
        self.assertEqual(list_files(year=2026), [])

    def test_load_downloads_and_formats_the_2025_collision_file(self):
        filename = f"{PREFIX}collision-2025.csv"
        csv_bytes = b"collision_index,collision_year,police_force\n012345,2025,1\n"
        url = f"https://data.dft.gov.uk/road-accidents-safety-data/{filename}"
        self.assertEqual(get_url(filename), url)
        with TemporaryDirectory() as directory:
            with patch("pystats19.source.urllib.request.urlopen", autospec=True, spec_set=True) as request:
                request.return_value = io.BytesIO(csv_bytes)
                data = load(filename, data_dir=directory, auto_download=True, convert_code_to_label=True)
                request.assert_called_once_with(url)
        self.assertEqual(data["collision_index"].tolist(), ["012345"])
        self.assertEqual(data["collision_year"].tolist(), [2025])
        self.assertEqual(data["police_force"].tolist(), ["Metropolitan Police"])


if __name__ == "__main__":
    unittest.main()
