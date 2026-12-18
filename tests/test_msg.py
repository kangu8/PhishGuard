"""Generate a small Unicode OLE message using only synthetic properties."""

from struct import pack, pack_into

from processor.engine import analyze


def sample():
    free, end, fat = 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFFFFD
    values = {
        "001A": "IPM.Note",
        "0037": "Synthetic",
        "1000": "Calendar",
        "5D01": "team@one.example",
    }
    props = bytes(32)
    streams = {}
    for tag, value in values.items():
        data = (value + "\0").encode("utf-16-le")
        streams["__substg1.0_" + tag + "001F"] = data
        props += pack("<IIII", int(tag + "001F", 16), 6, len(data), 0)
    streams["__properties_version1.0"] = props
    header = bytearray(512)
    header[:8] = bytes.fromhex("d0cf11e0a1b11ae1")
    pack_into("<5H", header, 24, 62, 3, 0xFFFE, 9, 6)
    pack_into("<9I", header, 40, 0, 1, 1, 0, 4096, 3, 1, end, 0)
    header[76:] = pack("<109I", 0, *([free] * 108))

    def sector(items):
        return pack("<128I", *items, *([free] * (128 - len(items))))

    def entry(name, kind, start, size, left=free, right=free, child=free, color=1):
        label = (name + "\0").encode("utf-16-le")
        return pack(
            "<64sHBBIII16sIQQIQ",
            label,
            len(label),
            kind,
            color,
            left,
            right,
            child,
            bytes(16),
            0,
            0,
            0,
            start,
            size,
        )

    mini = b""
    entries = []
    chain = []
    for i, (name, data) in enumerate(
        sorted(streams.items(), key=lambda x: (len(x[0]), x[0])), 1
    ):
        start = len(chain)
        count = (len(data) + 63) // 64
        mini += data.ljust(count * 64, b"\0")
        chain.extend([*range(start + 1, start + count), end])
        children = {2: (1, 3), 4: (2, 5)}.get(i, (free, free))
        entries.append(
            entry(name, 2, start, len(data), *children, color=int(i not in (1, 3)))
        )
    root = entry("Root Entry", 5, 4, len(mini), child=4)
    return (
        header
        + sector([fat, 2, end, end, end])
        + (root + b"".join(entries)).ljust(1024, b"\0")
        + sector(chain)
        + mini.ljust(512, b"\0")
    )


def test_a04_unicode_msg():
    result = analyze(bytes(sample()), "msg")
    assert result["subject"] == "Synthetic" and result["score"] == 0
    assert result["coverage"] == ["msg_subset"]
    assert result["indicators"][0]["value"] == "one[.]example"
