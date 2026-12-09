"""Run-time stand-ins for .t1 slices, so the subset source also runs as Python."""


class W(list):
    """A slice of 64-bit words: writing at index == length appends (as in .t1)."""
    def __setitem__(self, i, v):
        assert 0 <= v < 1 << 64, v
        if i == len(self): self.append(v)
        else: list.__setitem__(self, i, v)


class B(list):
    """A slice of octets."""
    def __setitem__(self, i, v):
        assert 0 <= v < 1 << 64, v
        if i == len(self): self.append(v & 255)
        else: list.__setitem__(self, i, v & 255)
