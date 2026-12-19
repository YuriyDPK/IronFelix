"""Verify C installation, navigation and screenshots. Optional CSV comparisons reuse the B protocol."""

import csv
import re
import sys

from isaac_report import SAVED, log, profile


def check_scene():
    for name in ("MikhailSandbox2", "MikhailMain"):
        s = log(name)
        assert "LogPython: Error" not in s and "UNavigationSystemV1::Build total execution time" in s, name
        assert re.search(r"NEV_VERIFIED .* 66 179", s), name
        assert "EAST_INSTANCES CTrees 542" in s
        if name == "MikhailSandbox2":
            assert re.search(r"NEV_APPLY .* 0 0 179", s)
    capture = log("MikhailPIE")
    assert 'rhiname="Metal"' in capture and "NEV_INSPECT_DONE" in capture
    assert "LogPython: Error" not in capture
    names = re.findall(r"NEV_CAPTURE (PIE_\w+)", capture)
    assert len(set(names)) == len(names) == 14
    for name in names:
        assert (SAVED / "Mikhail/Renders" / (name + ".png")).stat().st_size > 10000
    s = log("MikhailNavigation")
    assert 'rhiname="Metal"' in s and "NEV_INSPECT_DONE" in s and "LogPython: Error" not in s
    assert "MIKHAIL_OBSTRUCTION" not in s and "MIKHAIL_PARTIAL_LEG" not in s
    assert "MIKHAIL_LEGS C-A 34" in s and "MIKHAIL_LEGS C-B 51" in s
    assert "MIKHAIL_RESIDENT IronFelix_Mikhail 66" in s
    for event, total in (("NEV_PATH", 108), ("NEV_FLOOR", 105), ("MIKHAIL_SEAM", 5)):
        entries = [line for line in s.splitlines() if event + " " in line]
        assert len(entries) == total and all(" True" in e for e in entries), event
        print(event, len(entries))
    print("85 route segments, 14 Metal PIE captures")


if __name__ == "__main__":
    csv.field_size_limit(10000000)
    check_scene()
    for name in sys.argv[1:]:
        profile(name)
