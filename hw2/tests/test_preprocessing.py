import unittest

from processing.preprocessing import process_rate, process_weather


class PreprocessingTest(unittest.TestCase):
    def test_cold_weather_needs_warm_clothes(self):
        result = process_weather({"temp_c": -3.2, "description": "snow"})
        self.assertTrue(result["warm_clothes"])

    def test_warm_weather_no_warm_clothes(self):
        result = process_weather({"temp_c": 5, "description": "rain"})
        self.assertFalse(result["warm_clothes"])

    def test_empty_description_gets_default(self):
        result = process_weather({"temp_c": 5, "description": ""})
        self.assertEqual(result["description"], "нет описания")

    def test_expensive_rate(self):
        self.assertTrue(process_rate("EUR", 101)["expensive"])
        self.assertFalse(process_rate("USD", 92.15)["expensive"])


if __name__ == "__main__":
    unittest.main()
