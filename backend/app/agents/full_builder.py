"""Общая логика подбора и проверки полных 7-компонентных сборок ПК (включая корпус, БП, RAM, GPU, SSD)."""

from dataclasses import dataclass

from app.agents.contracts import Catalog
from app.mcp.specs_kb import HARDWARE_SPECS
from app.schemas import (
    BuildRequest,
    CheckStatus,
    CompatibilityIssue,
    CompatibilityReport,
    Currency,
    Part,
    PartCategory,
)

FULL_BUILD_CATEGORIES: tuple[PartCategory, ...] = (
    PartCategory.CPU,
    PartCategory.MOTHERBOARD,
    PartCategory.RAM,
    PartCategory.GPU,
    PartCategory.PSU,
    PartCategory.CASE,
    PartCategory.STORAGE,
)


def _fmt_rub(value: float) -> str:
    return f"{round(value):,}".replace(",", " ") + " ₽"


def check_full_compatibility(
    parts: list[Part], monitor_resolution: str | None = None
) -> CompatibilityReport:
    """Проверяет совместимость всех категорий: сокет, DDR4/DDR5, корпус/GPU, БП и баланс."""
    issues: list[CompatibilityIssue] = []
    by_cat: dict[PartCategory, list[Part]] = {}
    for part in parts:
        by_cat.setdefault(part.category, []).append(part)

    cpus = by_cat.get(PartCategory.CPU, [])
    boards = by_cat.get(PartCategory.MOTHERBOARD, [])
    rams = by_cat.get(PartCategory.RAM, [])
    gpus = by_cat.get(PartCategory.GPU, [])
    psus = by_cat.get(PartCategory.PSU, [])
    cases = by_cat.get(PartCategory.CASE, [])

    # 1. CPU <-> Motherboard socket
    for cpu in cpus:
        for board in boards:
            if cpu.normalized_socket and board.normalized_socket:
                if cpu.normalized_socket == board.normalized_socket:
                    issues.append(
                        CompatibilityIssue(
                            status=CheckStatus.OK,
                            message=f"Сокеты совпадают: {cpu.name} и {board.name} — {cpu.normalized_socket}.",
                            part_ids=[cpu.id, board.id],
                            source_url=board.spec_url or cpu.spec_url,
                        )
                    )
                else:
                    issues.append(
                        CompatibilityIssue(
                            status=CheckStatus.ERROR,
                            message=(
                                f"Конфликт сокетов: {cpu.name} ({cpu.normalized_socket}) "
                                f"не встанет в {board.name} ({board.normalized_socket})."
                            ),
                            part_ids=[cpu.id, board.id],
                            source_url=board.spec_url or cpu.spec_url,
                        )
                    )

    # 2. Motherboard <-> RAM generation (DDR4 vs DDR5)
    for ram in rams:
        ram_spec = HARDWARE_SPECS.get(ram.id)
        if not ram_spec or not ram_spec.memory_type:
            continue
        for board in boards:
            board_spec = HARDWARE_SPECS.get(board.id)
            if board_spec and board_spec.memory_type:
                if ram_spec.memory_type == board_spec.memory_type:
                    issues.append(
                        CompatibilityIssue(
                            status=CheckStatus.OK,
                            message=f"Память {ram.name} ({ram_spec.memory_type}) подходит к {board.name}.",
                            part_ids=[board.id, ram.id],
                            source_url=board.spec_url,
                        )
                    )
                else:
                    issues.append(
                        CompatibilityIssue(
                            status=CheckStatus.ERROR,
                            message=(
                                f"Несовместимая память: {ram.name} ({ram_spec.memory_type}) "
                                f"не подходит к {board.name} (поддерживает только {board_spec.memory_type})."
                            ),
                            part_ids=[board.id, ram.id],
                            source_url=board.spec_url,
                        )
                    )

    # 3. Case <-> Motherboard form factor & GPU length
    for case in cases:
        case_spec = HARDWARE_SPECS.get(case.id)
        if not case_spec:
            continue
        for board in boards:
            board_spec = HARDWARE_SPECS.get(board.id)
            if board_spec and board_spec.form_factor and case_spec.supported_form_factors:
                if board_spec.form_factor in case_spec.supported_form_factors:
                    issues.append(
                        CompatibilityIssue(
                            status=CheckStatus.OK,
                            message=f"Плата {board.name} ({board_spec.form_factor}) помещается в корпус {case.name}.",
                            part_ids=[case.id, board.id],
                            source_url=case.spec_url,
                        )
                    )
                else:
                    issues.append(
                        CompatibilityIssue(
                            status=CheckStatus.ERROR,
                            message=f"Корпус {case.name} не поддерживает форм-фактор {board_spec.form_factor}.",
                            part_ids=[case.id, board.id],
                            source_url=case.spec_url,
                        )
                    )
        for gpu in gpus:
            gpu_spec = HARDWARE_SPECS.get(gpu.id)
            if gpu_spec and gpu_spec.length_mm and case_spec.max_gpu_mm:
                if gpu_spec.length_mm <= case_spec.max_gpu_mm:
                    issues.append(
                        CompatibilityIssue(
                            status=CheckStatus.OK,
                            message=(
                                f"Видеокарта {gpu.name} (~{gpu_spec.length_mm} мм) помещается "
                                f"в {case.name} (лимит {case_spec.max_gpu_mm} мм)."
                            ),
                            part_ids=[case.id, gpu.id],
                            source_url=case.spec_url,
                        )
                    )
                else:
                    issues.append(
                        CompatibilityIssue(
                            status=CheckStatus.ERROR,
                            message=(
                                f"Конфликт габаритов: {gpu.name} (~{gpu_spec.length_mm} мм) длиннее "
                                f"лимита корпуса {case.name} ({case_spec.max_gpu_mm} мм)."
                            ),
                            part_ids=[case.id, gpu.id],
                            source_url=case.spec_url,
                        )
                    )

    # 4. PSU wattage headroom vs CPU + GPU TDP
    if psus and (cpus or gpus):
        psu = psus[0]
        psu_spec = HARDWARE_SPECS.get(psu.id)
        cpu_tdp = sum(spec.tdp_w if (spec := HARDWARE_SPECS.get(c.id)) else 125 for c in cpus)
        gpu_tdp = sum(spec.tdp_w if (spec := HARDWARE_SPECS.get(g.id)) else 200 for g in gpus)
        peak_load = cpu_tdp + gpu_tdp + 60
        recommended = round(peak_load * 1.25)
        if psu_spec and psu_spec.wattage_w:
            if psu_spec.wattage_w >= recommended:
                issues.append(
                    CompatibilityIssue(
                        status=CheckStatus.OK,
                        message=(
                            f"БП {psu.name} ({psu_spec.wattage_w} Вт) достаточен: "
                            f"пиковая нагрузка ~{peak_load} Вт (с запасом от {recommended} Вт)."
                        ),
                        part_ids=[psu.id],
                        source_url=psu.spec_url,
                    )
                )
            elif psu_spec.wattage_w >= peak_load:
                issues.append(
                    CompatibilityIssue(
                        status=CheckStatus.WARNING,
                        message=(
                            f"Малый запас БП {psu.name} ({psu_spec.wattage_w} Вт): "
                            f"пиковая нагрузка ~{peak_load} Вт, рекомендуется от {recommended} Вт."
                        ),
                        part_ids=[psu.id],
                        source_url=psu.spec_url,
                    )
                )
            else:
                issues.append(
                    CompatibilityIssue(
                        status=CheckStatus.ERROR,
                        message=(
                            f"Недостаточная мощность БП {psu.name} ({psu_spec.wattage_w} Вт) "
                            f"для пиковой нагрузки ~{peak_load} Вт."
                        ),
                        part_ids=[psu.id],
                        source_url=psu.spec_url,
                    )
                )
        if psu_spec and gpus and (gpu_spec := HARDWARE_SPECS.get(gpus[0].id)):
            if gpu_spec.requires_12vhpwr and not psu_spec.has_12vhpwr:
                issues.append(
                    CompatibilityIssue(
                        status=CheckStatus.WARNING,
                        message=(
                            f"Разъём питания GPU: {gpus[0].name} использует 16-pin 12VHPWR, "
                            f"у БП {psu.name} нет нативного кабеля (потребуется переходник на {gpu_spec.pcie_8pin_needed}× 8-pin PCIe)."
                        ),
                        part_ids=[psu.id, gpus[0].id],
                        source_url=psu.spec_url,
                    )
                )
            elif gpu_spec.pcie_8pin_needed > psu_spec.pcie_8pin_count and not (
                gpu_spec.requires_12vhpwr and psu_spec.has_12vhpwr
            ):
                issues.append(
                    CompatibilityIssue(
                        status=CheckStatus.ERROR,
                        message=(
                            f"Нехватка кабелей PCIe у БП {psu.name}: требуется "
                            f"{gpu_spec.pcie_8pin_needed}× 8-pin, доступно {psu_spec.pcie_8pin_count}."
                        ),
                        part_ids=[psu.id, gpus[0].id],
                        source_url=psu.spec_url,
                    )
                )

    # 5. Bottleneck check (CPU vs GPU + monitor resolution)
    if cpus and gpus:
        cpu_spec = HARDWARE_SPECS.get(cpus[0].id)
        gpu_spec = HARDWARE_SPECS.get(gpus[0].id)
        if cpu_spec and gpu_spec:
            diff = gpu_spec.perf_tier - cpu_spec.perf_tier
            res = (monitor_resolution or "").lower()
            if diff >= 2 and ("1080" in res or "fhd" in res or not res):
                issues.append(
                    CompatibilityIssue(
                        status=CheckStatus.WARNING,
                        message=(
                            f"Узкое место (CPU bottleneck): {cpus[0].name} может ограничивать "
                            f"{gpus[0].name} в разрешении 1080p/1440p."
                        ),
                        part_ids=[cpus[0].id, gpus[0].id],
                    )
                )
            elif diff <= -2:
                issues.append(
                    CompatibilityIssue(
                        status=CheckStatus.WARNING,
                        message=(
                            f"Дисбаланс под игры: мощный {cpus[0].name} избыточен для {gpus[0].name} "
                            "(оправдано только для рабочих CPU-задач)."
                        ),
                        part_ids=[cpus[0].id, gpus[0].id],
                    )
                )

    is_compatible = all(issue.status != CheckStatus.ERROR for issue in issues)
    return CompatibilityReport(is_compatible=is_compatible, issues=issues)


@dataclass
class FullBuildPlan:
    candidate_id_lists: list[list[str]]
    min_compatible_price: float
    min_compatible_parts: list[Part]
    affordable_count: int


def _select_case(
    cases: list[Part],
    gpu_length_mm: int,
    board_form_factor: str | None,
    preferred_brands: set[str],
    case_pref: str | None,
) -> Part | None:
    compat = [
        cs
        for cs in cases
        if (spec := HARDWARE_SPECS.get(cs.id)) is not None
        and spec.max_gpu_mm >= gpu_length_mm
        and (not board_form_factor or board_form_factor in spec.supported_form_factors)
    ]
    if not compat:
        return None
    pref_l = (case_pref or "").lower()

    def _case_rank(case: Part) -> tuple[int, float]:
        name_l = case.name.lower()
        bonus = 0
        if any(b in name_l for b in preferred_brands):
            bonus += 3
        if pref_l:
            if (
                "дерев" in pref_l or "тих" in pref_l or "fractal" in pref_l
            ) and "fractal" in name_l:
                bonus += 4
            elif (
                ("rgb" in pref_l or "подсвет" in pref_l) and ("rgb" in name_l or "ch560" in name_l)
            ) or (
                ("продув" in pref_l or "airflow" in pref_l)
                and ("lancool" in name_l or "flow" in name_l or "ch560" in name_l)
            ):
                bonus += 3
            elif any(tok in name_l for tok in pref_l.split() if len(tok) >= 3):
                bonus += 4
        # Если явных предпочтений нет — умеренный баланс между ценой и продуваемостью (Lancool 216 / Cougar / CH560)
        return (-bonus, case.price)

    return sorted(compat, key=_case_rank)[0]


def _select_psu(
    psus: list[Part],
    required_wattage: int,
    gpu_tier: int,
    preferred_brands: set[str],
) -> Part | None:
    compat = [
        p
        for p in psus
        if (spec := HARDWARE_SPECS.get(p.id)) is not None and spec.wattage_w >= required_wattage
    ]
    if not compat:
        return None

    def _psu_rank(psu: Part) -> tuple[int, float]:
        name_l = psu.name.lower()
        bonus = 1 if any(b in name_l for b in preferred_brands) else 0
        # Для старших видеокарт (RTX 4070 SUPER+ / RX 7800 XT+) предпочитаем модульный ATX 3.0/3.1 (750–850W)
        if gpu_tier >= 3 and ("850" in name_l or "750" in name_l) and "pf700" not in name_l:
            bonus += 2
        return (-bonus, psu.price)

    return sorted(compat, key=_psu_rank)[0]


def _select_ram(
    rams: list[Part],
    mem_type: str,
    cpu_tier: int,
    preferred_brands: set[str],
    prefer_rgb: bool,
) -> Part | None:
    compat = [
        r
        for r in rams
        if (spec := HARDWARE_SPECS.get(r.id)) is not None and spec.memory_type == mem_type
    ]
    if not compat:
        return None

    def _ram_rank(ram: Part) -> tuple[int, float]:
        name_l = ram.name.lower()
        bonus = 1 if any(b in name_l for b in preferred_brands) else 0
        if prefer_rgb and "rgb" in name_l:
            bonus += 2
        if cpu_tier >= 4 and "trident" in name_l:
            bonus += 1
        return (-bonus, ram.price)

    return sorted(compat, key=_ram_rank)[0]


def _select_storage(
    storages: list[Part],
    is_workstation: bool,
    budget_rub: float,
    preferred_brands: set[str],
) -> Part | None:
    if not storages:
        return None

    def _ssd_rank(ssd: Part) -> tuple[int, float]:
        spec = HARDWARE_SPECS.get(ssd.id)
        tier = spec.perf_tier if spec else 1
        bonus = 1 if any(b in ssd.name.lower() for b in preferred_brands) else 0
        if (is_workstation or budget_rub >= 200_000) and tier >= 3:
            bonus += 2
        return (-bonus, ssd.price)

    return sorted(storages, key=_ssd_rank)[0]


def pick_full_builds(
    catalog: Catalog,
    budget_rub: float,
    owned: list[Part],
    preferred_brands: list[str] | None = None,
    case_pref: str | None = None,
    use_case: str | None = None,
) -> FullBuildPlan:
    """Подбирает 2–3 полные совместимые сборки из 7 категорий (включая корпус, БП, RAM, GPU, SSD)."""
    all_parts = catalog.list_parts()
    by_cat: dict[PartCategory, list[Part]] = {}
    for part in all_parts:
        by_cat.setdefault(part.category, []).append(part)

    owned_by_cat: dict[PartCategory, list[Part]] = {}
    for part in owned:
        owned_by_cat.setdefault(part.category, []).append(part)
    owned_ids = {p.id for p in owned}

    # Если в одной категории уже задано >1 детали (например, конфликт), проверять будем сами owned
    if any(len(items) > 1 for items in owned_by_cat.values()):
        return FullBuildPlan([], 0.0, [], 0)

    cpus = owned_by_cat.get(PartCategory.CPU) or by_cat.get(PartCategory.CPU, [])
    boards = owned_by_cat.get(PartCategory.MOTHERBOARD) or by_cat.get(PartCategory.MOTHERBOARD, [])
    rams = owned_by_cat.get(PartCategory.RAM) or by_cat.get(PartCategory.RAM, [])
    gpus = owned_by_cat.get(PartCategory.GPU) or by_cat.get(PartCategory.GPU, [])
    psus = owned_by_cat.get(PartCategory.PSU) or by_cat.get(PartCategory.PSU, [])
    cases = owned_by_cat.get(PartCategory.CASE) or by_cat.get(PartCategory.CASE, [])
    storages = owned_by_cat.get(PartCategory.STORAGE) or by_cat.get(PartCategory.STORAGE, [])

    preferred = {b.lower() for b in (preferred_brands or [])}
    is_workstation = use_case == "монтаж и 3D"
    prefer_rgb = bool(case_pref and ("rgb" in case_pref.lower() or "подсвет" in case_pref.lower()))

    candidates: list[tuple[float, int, list[Part]]] = []
    for cpu in cpus:
        for board in boards:
            if cpu.normalized_socket != board.normalized_socket:
                continue
            b_spec = HARDWARE_SPECS.get(board.id)
            mem_type = b_spec.memory_type if b_spec else "DDR5"
            c_spec = HARDWARE_SPECS.get(cpu.id)
            if not c_spec:
                continue
            ram = _select_ram(rams, mem_type, c_spec.perf_tier, preferred, prefer_rgb)
            if ram is None:
                continue

            for gpu in gpus:
                g_spec = HARDWARE_SPECS.get(gpu.id)
                if not g_spec:
                    continue
                if g_spec.perf_tier - c_spec.perf_tier >= 3 and len(cpus) > 1:
                    continue

                req_watt = round((c_spec.tdp_w + g_spec.tdp_w + 60) * 1.25)
                psu = _select_psu(psus, req_watt, g_spec.perf_tier, preferred)
                if psu is None:
                    continue

                case = _select_case(
                    cases,
                    g_spec.length_mm,
                    b_spec.form_factor if b_spec else None,
                    preferred,
                    case_pref,
                )
                if case is None:
                    continue

                storage = _select_storage(storages, is_workstation, budget_rub, preferred)
                if storage is None:
                    continue

                part_list = [cpu, board, ram, gpu, psu, case, storage]
                purchase_price = sum(p.price for p in part_list if p.id not in owned_ids)
                brand_bonus = sum(
                    1 for p in part_list if any(b in p.name.lower() for b in preferred)
                )
                tier_gap = abs(g_spec.perf_tier - c_spec.perf_tier)
                balance_bonus = 20 if tier_gap <= 1 else -15 * tier_gap
                primary_tier = c_spec.perf_tier if is_workstation else g_spec.perf_tier
                score = brand_bonus * 12 + balance_bonus + primary_tier * 8
                candidates.append((purchase_price, score, part_list))

    candidates.sort(key=lambda item: item[0])
    min_price = candidates[0][0] if candidates else 0.0
    min_parts = candidates[0][2] if candidates else []
    affordable = [c for c in candidates if c[0] <= budget_rub]

    picked: list[list[str]] = []
    seen_pairs: set[tuple[str, str]] = set()
    if affordable:
        diverse = sorted(affordable, key=lambda item: (-item[1], -item[0]))
        for _price, _score, parts in diverse:
            pair = (parts[0].id, parts[3].id)  # (cpu_id, gpu_id)
            if pair not in seen_pairs:
                seen_pairs.add(pair)
                picked.append([p.id for p in parts])
            if len(picked) == 3:
                break
        cheapest_ids = [p.id for p in affordable[0][2]]
        if cheapest_ids not in picked and len(picked) < 3:
            picked.append(cheapest_ids)

    return FullBuildPlan(
        candidate_id_lists=picked,
        min_compatible_price=min_price,
        min_compatible_parts=min_parts,
        affordable_count=len(affordable),
    )


def explain_empty_full_build(request: BuildRequest, owned: list[Part], plan: FullBuildPlan) -> str:
    """Поясняет, почему не найдена полная 7-детальная сборка."""
    if request.currency != Currency.RUB:
        return (
            f"Полный подбор поддерживает только бюджет в рублях (RUB), "
            f"передана валюта {request.currency.value}."
        )
    if not plan.min_compatible_parts:
        return (
            "Не удалось подобрать совместимую полную сборку с указанными уже имеющимися деталями "
            "(проверьте сокет, тип памяти DDR4/DDR5, мощность БП и длину видеокарты для корпуса)."
        )
    shortfall = max(plan.min_compatible_price - request.budget, 0.0)
    summary = ", ".join(p.name for p in plan.min_compatible_parts[:4]) + " и др."
    return (
        f"Недостаточно бюджета ({_fmt_rub(request.budget)}) для полной сборки из 7 комплектующих "
        f"(с корпусом, БП, RAM, GPU и SSD): минимальная совместимая сборка ({summary}) стоит "
        f"{_fmt_rub(plan.min_compatible_price)} — не хватает {_fmt_rub(shortfall)}."
    )
