import re

with open("ROADMAP.md", "r", encoding="utf-8") as f:
    content = f.read()

content = content.replace("Raspberry Pi", "ESP-32")
content = content.replace("172.20.10.2", "IP_ESP32")

with open("ROADMAP.md", "w", encoding="utf-8") as f:
    f.write(content)
print("Roadmap updated for ESP32")
