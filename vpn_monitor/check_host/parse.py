from typing import Any


def select_nodes(data: Any) -> list[str]:
    nodes = data.get("nodes", {}) if isinstance(data, dict) else {}
    by_country: dict[str, list[str]] = {}
    if isinstance(nodes, dict):
        for name, info in nodes.items():
            location = info.get("location") if isinstance(info, dict) else None
            if isinstance(location, list) and location:
                by_country.setdefault(str(location[0]).lower(), []).append(name)
    ru = by_country.pop("ru", [])
    controls = [names[0] for names in by_country.values()]
    return ru[:3] + controls[:2] if ru and controls else []


def ru_verdict(results: Any, countries: dict[str, str]) -> bool | None:
    if not isinstance(results, dict):
        return None
    ru = [
        probe_outcome(results.get(node))
        for node, country in countries.items()
        if country == "ru"
    ]
    if True in ru:
        return True
    if (
        len(ru) >= 2
        and all(outcome is False for outcome in ru)
        and any(
            probe_outcome(results.get(node)) is True
            for node, country in countries.items()
            if country != "ru"
        )
    ):
        return False
    return None


def probe_outcome(value: Any) -> bool | None:
    if not isinstance(value, list):
        return None
    failed = False
    for result in value:
        if not isinstance(result, list) or len(result) < 4:
            continue
        if str(result[3]).isdigit() and 100 <= int(result[3]) <= 599:
            return True
        if result[0] == 1:
            return True
        failed |= result[0] == 0 and bool(result[2]) and result[3] is None
    return False if failed else None
