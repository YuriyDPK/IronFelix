"""Production and paired Metal runs share the same camera transforms, streaming and M4 settings."""

from pathlib import Path

exterior = dict(
    Portico="107677 446376 151 8 91.523 0",
    Cathedral="136852 433198 151 17 91.26 0",
    Station="219600 219800 155 6 90 0",
    Works="-601500 -291860 155 6 -65 0",
    Nevsky="3481 -14665 166 4 108.04 0",
    Wawelberg="1251 -1685 166 8 -115.4 0",
)

# For inspection spawn in the centre of the passage. Keep the old fixed factory
# camera as the fourth paired sample so the baseline cannot drift.
gate = "-600935 -291609 160 6 -65 0"
stream = (
    (Path(__file__).resolve().parents[2] / "Petrograd/M4Streaming.args")
    .read_text()
    .strip()
    .replace(
        "Editor.AsyncStaticMeshPlayInEditorDistance=100",
        "Editor.AsyncStaticMeshPlayInEditorDistance=60",
    )
)
base = "r.VolumetricCloud.ViewRaySampleMaxCount 48,r.VolumetricCloud.Shadow.ViewRaySampleMaxCount 6,r.Visibility.FrustumCull.UseOctree 1,r.Visibility.FrustumCull.UseSphereTestFirst 1"

# Same primitives, occlusion tests and draw distance. Change CPU job sizes only.
active = (base + ",r.Visibility.FrustumCull.NumPrimitivesPerTask 512"
          ",r.Visibility.OcclusionCull.MaxQueriesPerTask 96"
          ",r.Visibility.Relevance.NumPrimitivesPerPacket 128")


def short_retention():
    """Same streaming and visuals, shorter delay only for unused allocator pages."""
    assert "mi.MemoryResetDelay=500," in stream
    return stream.replace("mi.MemoryResetDelay=500,", "mi.MemoryResetDelay=100,")
