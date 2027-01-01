"""Conceptual lifecycle model only; Docker daemon unavailable."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Image:
    digest: str
    files: frozenset[str]


@dataclass
class Volume:
    files: set[str] = field(default_factory=set)


@dataclass
class Container:
    image: Image
    volume: Volume | None = None
    writable: set[str] = field(default_factory=set)
    published_ports: set[int] = field(default_factory=set)

    def files(self):
        return self.image.files | self.writable | (self.volume.files if self.volume else set())


image = Image("sha256:teaching", frozenset({"app.py"}))
volume = Volume()
c1 = Container(image, volume)
c1.writable.add("temporary.log")
volume.files.add("upload.bin")
assert "temporary.log" in c1.files() and "upload.bin" in c1.files()
assert 8080 not in c1.published_ports
c1.published_ports.add(8080)
assert 8080 in c1.published_ports
del c1
c2 = Container(image, volume)
assert "temporary.log" not in c2.files()
assert "upload.bin" in c2.files() and image.files == frozenset({"app.py"})
print("TOOL-CONTAINER: separate writable layer, volume persistence and explicit port model passed")
