import re

with open("main.py", "r", encoding="utf-8") as f:
    content = f.read()

old_env = """os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--enable-features=UseOzonePlatform --ozone-platform=wayland --no-sandbox"
os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1\"\"\""""

content = re.sub(
    r'# Настройки для Wayland.*?import database',
    r'''os.environ["QT_QPA_PLATFORM"] = "xcb"
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--no-sandbox"
os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"

import database''',
    content, flags=re.DOTALL
)

with open("main.py", "w", encoding="utf-8") as f:
    f.write(content)
print("Wayland ozone crash patched")
