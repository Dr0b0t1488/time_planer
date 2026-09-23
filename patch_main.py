import re

with open("main.py", "r", encoding="utf-8") as f:
    content = f.read()

new_method = """
    def format_schedule_html(self, data):
        if not data or 'payload' not in data or not data['payload']:
            return "<i>Нет расписания на этот день.</i>"
            
        html = ""
        for day in data['payload']:
            date_str = day.get('date', '')
            html += f"<h3 style='color: #a6e3a1;'>📅 Расписание на {date_str}</h3>"
            lessons = day.get('lessons', [])
            if not lessons:
                html += "<p>Нет уроков</p>"
                continue
                
            html += "<table width='100%' cellpadding='8' cellspacing='0' style='border-collapse: collapse;'>"
            for i, lesson in enumerate(lessons):
                b_time = lesson.get('begin_time', '')
                e_time = lesson.get('end_time', '')
                
                subject = lesson.get('subject_name')
                if not subject:
                    # Для кружков название иногда лежит в group_name
                    subject = lesson.get('group_name', 'Без названия')
                    # Очищаем длинные названия кружков
                    if "Шкул" in subject or "(" in subject:
                        parts = subject.split('(')
                        if len(parts) > 1:
                            subject = parts[1].replace(')', '').strip()
                
                topic = lesson.get('lesson_name') or ""
                if topic:
                    topic = f"<br><span style='color: #bac2de; font-size: 13px;'><i>{topic.strip()}</i></span>"
                    
                bg_color = "#313244" if i % 2 == 0 else "#1e1e2e"
                
                # Доп. образование
                icon = "📚"
                if lesson.get('lesson_education_type') == 'AE':
                    icon = "🏃"
                
                html += f\"\"\"
                <tr style='background-color: {bg_color}; border-bottom: 1px solid #45475a;'>
                    <td width='15%' style='color: #f9e2af; font-weight: bold; font-size: 14px;'>{b_time}<br>{e_time}</td>
                    <td width='85%' style='color: #cdd6f4; font-size: 15px;'><b>{icon} {subject}</b>{topic}</td>
                </tr>
                \"\"\"
            html += "</table><br>"
        return html

    def fetch_schedule(self):"""

content = content.replace("    def fetch_schedule(self):", new_method)

old_fetch_logic = """        if err:
            self.result_text.append(f"<span style='color: red;'>[-] Ошибка: {err}</span>")
        else:
            pretty_json = json.dumps(data, indent=2, ensure_ascii=False)
            self.result_text.append(f"<span style='color: cyan;'>Ответ от МЭШ:</span>\\n<pre>{pretty_json}</pre>")"""

new_fetch_logic = """        if err:
            self.result_text.append(f"<span style='color: red;'>[-] Ошибка: {err}</span>")
        else:
            html_schedule = self.format_schedule_html(data)
            self.result_text.clear()
            self.result_text.append(html_schedule)"""

content = content.replace(old_fetch_logic, new_fetch_logic)

with open("main.py", "w", encoding="utf-8") as f:
    f.write(content)
print("Patched!")
