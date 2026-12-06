import csv
import unittest
from pathlib import Path

CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "components.csv"


def load_components(path: Path = CSV_PATH) -> dict[str, dict[str, str]]:
    """Загружает комплектующие из CSV-файла в словарь с ключом по названию модели.

    Args:
        path: Путь к CSV-файлу с комплектующими.

    Returns:
        Словарь, отображающий название модели в словарь с данными строки.
    """
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        return {row["name"]: row for row in reader}


def is_cpu_motherboard_compatible(
    cpu: dict[str, str],
    motherboard: dict[str, str],
) -> bool:
    """Проверяет совместимость процессора и материнской платы по сокету.

    Args:
        cpu: Запись о процессоре.
        motherboard: Запись о материнской плате.

    Returns:
        True, если обе записи корректны (CPU и Motherboard) и их сокеты совпадают.
    """
    if cpu.get("category") != "CPU":
        return False
    if motherboard.get("category") != "Motherboard":
        return False
    cpu_socket = cpu.get("socket", "").strip()
    mb_socket = motherboard.get("socket", "").strip()
    return bool(cpu_socket and cpu_socket == mb_socket)


class TestCompatibility(unittest.TestCase):
    """Тесты совместимости процессоров и материнских плат по сокету."""

    @classmethod
    def setUpClass(cls) -> None:
        """Загружает каталог комплектующих один раз для всех тестов класса."""
        cls.components = load_components()

    def test_compatible_cpu_and_motherboard(self) -> None:
        """Проверяет, что процессор и плата с одинаковым сокетом совместимы."""
        cpu = self.components["Intel Core i5-14600K"]
        motherboard = self.components["ASUS TUF GAMING B760-PLUS WIFI"]
        self.assertTrue(is_cpu_motherboard_compatible(cpu, motherboard))

    def test_incompatible_cpu_and_motherboard(self) -> None:
        """Проверяет, что процессор и плата с разными сокетами несовместимы."""
        cpu = self.components["AMD Ryzen 5 7600X"]
        motherboard = self.components["ASUS TUF GAMING B760-PLUS WIFI"]
        self.assertFalse(is_cpu_motherboard_compatible(cpu, motherboard))


if __name__ == "__main__":
    unittest.main()
