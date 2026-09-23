import re

with open("main.py", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Add Qt high DPI env vars and AA settings at the top
top_imports_old = """os.environ["QT_QPA_PLATFORM"] = "xcb"
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--no-sandbox --disable-gpu"

import database"""

top_imports_new = """os.environ["QT_QPA_PLATFORM"] = "xcb"
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--no-sandbox --disable-gpu"
os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"

import database"""
content = content.replace(top_imports_old, top_imports_new)

# 2. Add QFont to imports
content = content.replace("from PyQt6.QtGui import QColor", "from PyQt6.QtGui import QColor, QFont")

# 3. Add CSS font-smoothing to render_schedule
css_old = """            body {
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
                background-color: transparent;
                color: #1D1D1F;
                margin: 0; padding: 10px;
                animation: fadeIn 0.4s ease-out;
            }"""

css_new = """            body {
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
                background-color: transparent;
                color: #1D1D1F;
                margin: 0; padding: 10px;
                animation: fadeIn 0.4s ease-out;
                -webkit-font-smoothing: antialiased;
                -moz-osx-font-smoothing: grayscale;
                text-rendering: optimizeLegibility;
            }"""
content = content.replace(css_old, css_new)

# 4. Set application font antialiasing
main_old = """if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    # Глобальный цвет фона
    app.setStyleSheet("QMainWindow { background-color: #F5F5F7; } QDialog { background-color: #F5F5F7; }")"""

main_new = """if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    # Принудительное сглаживание шрифтов для PyQt виджетов
    font = app.font()
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    app.setFont(font)
    
    # Глобальный цвет фона
    app.setStyleSheet("QMainWindow { background-color: #F5F5F7; } QDialog { background-color: #F5F5F7; }")"""
content = content.replace(main_old, main_new)

with open("main.py", "w", encoding="utf-8") as f:
    f.write(content)
print("Fonts patched!")
