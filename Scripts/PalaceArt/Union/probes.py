"""Probe support and clearances at the authored floor heights in the combined map."""

import re


def probe():
    q = [u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE, False]
    results = {}

    def test(a, b, r=0):
        if r:
            return u.SystemLibrary.capsule_trace_single(world, V(*a), V(*b), r, 90, *q)
        return u.SystemLibrary.line_trace_single(world, V(*a), V(*b), *q)

    def point(p, delta=0):
        return [p[0], p[1], p[2] + delta]

    def describe(hit):
        text = hit.export_text()
        comp = re.search("Component=[^,]*?PersistentLevel[.]([^.,]+)", text)
        return names.get(comp[1], comp[1]) if comp else text[:190]

    names = {a.get_name(): k for k, a in actors.items()}
    total = 0
    for key, line in plan["routes"].items():
        issues = []
        length = 0
        steps = 0
        prev = None
        for a, b in zip(line, line[1:]):
            length += math.dist(a, b)
            n = max(1, math.ceil(math.dist(a, b) / 65))
            for j in range(0 if not steps else 1, n + 1):
                p = [x + (y - x) * j / n for x, y in zip(a, b)]
                steps += 1
                h = test(point(p, 30), point(p, -37))
                if not h:
                    issues.append(["gap", p])
                if prev:
                    h = test(point(prev, 120), point(p, 120), 42)
                    if h:
                        issues.append(["block", p, describe(h)])
                prev = p
        total += steps
        results[key] = dict(points=steps, length_cm=round(length, 1), issues=issues)
    walls = [k for k, (a, b) in plan["blocks"].items() if not test(a, b, 42)]
    for key, (a, b) in plan.get("rays", {}).items():
        hit = test(a, b)
        expected = key.rsplit("_", 1)[0] if key.startswith("KC17") else key.rstrip("NS")
        if (
            not hit
            or not describe(hit).startswith(expected + "_")
            and describe(hit) != expected
        ):
            walls.append([key, describe(hit) if hit else "miss"])
    stairs = [
        (k, i)
        for k, line in plan["stairs"].items()
        for i, p in enumerate(line)
        if not test(point(p, 10), point(p, -11))
        or test(point(p, 125), point(p, 131), 42)
    ]
    failures = {k: len(r["issues"]) for k, r in results.items() if r["issues"]}
    dump(
        out / "routes.json",
        dict(routes=results, walls=walls, stairs=stairs, samples=total),
    )
    print("UNION_PROBES", total, len(walls), len(stairs), failures)
    return not (walls or stairs or failures)
