import re

with open("main.py", "r", encoding="utf-8") as f:
    content = f.read()

old_env = """os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--enable-features=UseOzonePlatform --ozone-platform=wayland --no-sandbox"
os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1\"\"\""""

# Let's just find the whole block and replace it
import sys
content = re.sub(
    r'# Убираем жесткую привязку.*?import database',
    r'''os.environ["QT_QPA_PLATFORM"] = "xcb"
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--no-sandbox"
os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"

import database''',
    content, flags=re.DOTALL
)

main_block = """if __name__ == "__main__":
    app = QApplication(sys.argv)"""

main_new = """if __name__ == "__main__":
    if hasattr(Qt.HighDpiScaleFactorRoundingPolicy, "PassThrough"):
        QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)"""

content = content.replace(main_block, main_new)

with open("main.py", "w", encoding="utf-8") as f:
    f.write(content)

print("Crash patched")
