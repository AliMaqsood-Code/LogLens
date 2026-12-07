from app.ml.parsers import registry
from app.ml.parsers.openstack import load_structured_csv

text = "\n".join(load_structured_csv("dataset/OpenStack_2k.log_structured.csv")["raw"])

p, s = registry.detect_format(text)
print("openstack text ->", p.name, s)
p, s = registry.detect_format("hello\nthis is not a log")
print("garbage ->", p, s)
p, s = registry.detect_format("")
print("empty ->", p, s)

mixed = "\n".join(text.splitlines()[:6] + ["junk"] * 6)  # only half the lines match
p, s = registry.detect_format(mixed)
print("half junk ->", p, s)

print(registry.list_formats())
print(registry.allowed_extensions())
try:
    registry.get_parser("apache")
except registry.UnknownFormatError as e:
    print("error:", e)