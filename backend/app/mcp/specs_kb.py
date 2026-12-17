"""Технические характеристики комплектующих из документации (для полной проверки)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class HardwareSpec:
    """Расширенные характеристики детали из даташитов (data/docs)."""

    memory_type: str | None = None  # "DDR4" | "DDR5"
    tdp_w: int = 0  # Пиковый TDP / TGP в ваттах
    wattage_w: int = 0  # Мощность БП в ваттах
    length_mm: int = 0  # Длина видеокарты
    max_gpu_mm: int = 0  # Максимальная длина видеокарты в корпусе
    form_factor: str | None = None  # "ATX" | "mATX"
    supported_form_factors: tuple[str, ...] = ()
    perf_tier: int = 2  # 1 = entry/mid, 2 = mid-high, 3 = high, 4 = flagship
    vram_gb: int = 0
    doc_ref: str = ""


# Справочник по ID из data/components.csv (соответствует data/docs/*.md)
HARDWARE_SPECS: dict[str, HardwareSpec] = {
    # CPU (1-10)
    "1": HardwareSpec(
        memory_type="DDR5", tdp_w=253, perf_tier=4, doc_ref="01_intel_lga1700_cpus:стр.3"
    ),
    "2": HardwareSpec(
        memory_type="DDR5", tdp_w=253, perf_tier=4, doc_ref="01_intel_lga1700_cpus:стр.3"
    ),
    "3": HardwareSpec(
        memory_type="DDR5", tdp_w=181, perf_tier=3, doc_ref="01_intel_lga1700_cpus:стр.3"
    ),
    "4": HardwareSpec(
        memory_type="DDR5", tdp_w=148, perf_tier=1, doc_ref="01_intel_lga1700_cpus:стр.3"
    ),
    "5": HardwareSpec(
        memory_type="DDR5", tdp_w=250, perf_tier=4, doc_ref="02_intel_lga1851_cpus:стр.3"
    ),
    "6": HardwareSpec(
        memory_type="DDR5", tdp_w=159, perf_tier=3, doc_ref="02_intel_lga1851_cpus:стр.3"
    ),
    "7": HardwareSpec(
        memory_type="DDR5", tdp_w=230, perf_tier=4, doc_ref="03_amd_am5_am4_cpus:стр.3"
    ),
    "8": HardwareSpec(
        memory_type="DDR5", tdp_w=162, perf_tier=4, doc_ref="03_amd_am5_am4_cpus:стр.3"
    ),
    "9": HardwareSpec(
        memory_type="DDR5", tdp_w=142, perf_tier=2, doc_ref="03_amd_am5_am4_cpus:стр.3"
    ),
    "10": HardwareSpec(
        memory_type="DDR4", tdp_w=142, perf_tier=2, doc_ref="03_amd_am5_am4_cpus:стр.2"
    ),
    # Motherboards (11-20)
    "11": HardwareSpec(
        memory_type="DDR5", form_factor="ATX", doc_ref="04_motherboards_lga1700_lga1851:стр.3"
    ),
    "12": HardwareSpec(
        memory_type="DDR5", form_factor="ATX", doc_ref="04_motherboards_lga1700_lga1851:стр.3"
    ),
    "13": HardwareSpec(
        memory_type="DDR5", form_factor="ATX", doc_ref="04_motherboards_lga1700_lga1851:стр.1"
    ),
    "14": HardwareSpec(
        memory_type="DDR5", form_factor="mATX", doc_ref="04_motherboards_lga1700_lga1851:стр.2"
    ),
    "15": HardwareSpec(
        memory_type="DDR5", form_factor="ATX", doc_ref="04_motherboards_lga1700_lga1851:стр.4"
    ),
    "16": HardwareSpec(
        memory_type="DDR5", form_factor="ATX", doc_ref="04_motherboards_lga1700_lga1851:стр.4"
    ),
    "17": HardwareSpec(
        memory_type="DDR5", form_factor="ATX", doc_ref="05_motherboards_am5_am4:стр.3"
    ),
    "18": HardwareSpec(
        memory_type="DDR5", form_factor="ATX", doc_ref="05_motherboards_am5_am4:стр.2"
    ),
    "19": HardwareSpec(
        memory_type="DDR5", form_factor="ATX", doc_ref="05_motherboards_am5_am4:стр.1"
    ),
    "20": HardwareSpec(
        memory_type="DDR4", form_factor="ATX", doc_ref="05_motherboards_am5_am4:стр.4"
    ),
    # GPUs (21-30)
    "21": HardwareSpec(
        tdp_w=450, length_mm=358, perf_tier=4, vram_gb=24, doc_ref="07_nvidia_rtx40_gpus:стр.1"
    ),
    "22": HardwareSpec(
        tdp_w=320, length_mm=340, perf_tier=4, vram_gb=16, doc_ref="07_nvidia_rtx40_gpus:стр.2"
    ),
    "23": HardwareSpec(
        tdp_w=285, length_mm=320, perf_tier=3, vram_gb=16, doc_ref="07_nvidia_rtx40_gpus:стр.3"
    ),
    "24": HardwareSpec(
        tdp_w=220, length_mm=305, perf_tier=3, vram_gb=12, doc_ref="07_nvidia_rtx40_gpus:стр.3"
    ),
    "25": HardwareSpec(
        tdp_w=165, length_mm=270, perf_tier=2, vram_gb=8, doc_ref="07_nvidia_rtx40_gpus:стр.4"
    ),
    "26": HardwareSpec(
        tdp_w=115, length_mm=250, perf_tier=1, vram_gb=8, doc_ref="07_nvidia_rtx40_gpus:стр.4"
    ),
    "27": HardwareSpec(
        tdp_w=355, length_mm=345, perf_tier=4, vram_gb=24, doc_ref="08_amd_rx7000_gpus:стр.1"
    ),
    "28": HardwareSpec(
        tdp_w=315, length_mm=330, perf_tier=3, vram_gb=20, doc_ref="08_amd_rx7000_gpus:стр.2"
    ),
    "29": HardwareSpec(
        tdp_w=263, length_mm=310, perf_tier=3, vram_gb=16, doc_ref="08_amd_rx7000_gpus:стр.3"
    ),
    "30": HardwareSpec(
        tdp_w=245, length_mm=300, perf_tier=2, vram_gb=12, doc_ref="08_amd_rx7000_gpus:стр.4"
    ),
    # RAM (31-35)
    "31": HardwareSpec(memory_type="DDR5", doc_ref="06_ddr5_ddr4_memory_guide:стр.2"),
    "32": HardwareSpec(memory_type="DDR5", doc_ref="06_ddr5_ddr4_memory_guide:стр.2"),
    "33": HardwareSpec(memory_type="DDR5", doc_ref="06_ddr5_ddr4_memory_guide:стр.2"),
    "34": HardwareSpec(memory_type="DDR4", doc_ref="06_ddr5_ddr4_memory_guide:стр.3"),
    "35": HardwareSpec(memory_type="DDR4", doc_ref="06_ddr5_ddr4_memory_guide:стр.3"),
    # PSU (36-40)
    "36": HardwareSpec(wattage_w=850, doc_ref="09_psu_atx3_and_wattage:стр.2"),
    "37": HardwareSpec(wattage_w=850, doc_ref="09_psu_atx3_and_wattage:стр.2"),
    "38": HardwareSpec(wattage_w=750, doc_ref="09_psu_atx3_and_wattage:стр.3"),
    "39": HardwareSpec(wattage_w=850, doc_ref="09_psu_atx3_and_wattage:стр.2"),
    "40": HardwareSpec(wattage_w=700, doc_ref="09_psu_atx3_and_wattage:стр.4"),
    # Case (41-45)
    "41": HardwareSpec(
        max_gpu_mm=355,
        supported_form_factors=("ATX", "mATX"),
        doc_ref="10_pc_cases_clearance_airflow:стр.1",
    ),
    "42": HardwareSpec(
        max_gpu_mm=410,
        supported_form_factors=("ATX", "mATX"),
        doc_ref="10_pc_cases_clearance_airflow:стр.2",
    ),
    "43": HardwareSpec(
        max_gpu_mm=392,
        supported_form_factors=("ATX", "mATX"),
        doc_ref="10_pc_cases_clearance_airflow:стр.3",
    ),
    "44": HardwareSpec(
        max_gpu_mm=380,
        supported_form_factors=("ATX", "mATX"),
        doc_ref="10_pc_cases_clearance_airflow:стр.4",
    ),
    "45": HardwareSpec(
        max_gpu_mm=390,
        supported_form_factors=("ATX", "mATX"),
        doc_ref="10_pc_cases_clearance_airflow:стр.4",
    ),
    # Storage (46-50)
    "46": HardwareSpec(perf_tier=4, doc_ref="11_nvme_ssd_storage_guide:стр.2"),
    "47": HardwareSpec(perf_tier=4, doc_ref="11_nvme_ssd_storage_guide:стр.2"),
    "48": HardwareSpec(perf_tier=4, doc_ref="11_nvme_ssd_storage_guide:стр.2"),
    "49": HardwareSpec(perf_tier=3, doc_ref="11_nvme_ssd_storage_guide:стр.3"),
    "50": HardwareSpec(perf_tier=1, doc_ref="11_nvme_ssd_storage_guide:стр.4"),
}
