import re

with open("main.py", "r", encoding="utf-8") as f:
    content = f.read()

# Мы заменим целиком метод render_schedule
old_method_pattern = r"    def render_schedule\(self\):.*?(?=    def on_link_clicked)"
new_method = """    def render_schedule(self):
        date_str = self.selected_date.strftime("%Y-%m-%d")
        day_data = self.week_data.get(date_str, {})
        
        lessons = day_data.get('lessons', [])
        
        # Единая цветовая гамма (Catppuccin Mocha) вынесена в CSS блок
        css = \"\"\"
        <style>
            body { background-color: #1e1e2e; color: #cdd6f4; font-family: sans-serif; font-size: 14px; }
            h2 { color: #cba6f7; margin-bottom: 5px; margin-top: 0; }
            .subtitle { color: #a6adc8; margin-bottom: 15px; font-size: 13px; }
            table { width: 100%; border-collapse: collapse; margin-top: 10px; }
            td { padding: 12px 8px; border-bottom: 1px solid #45475a; vertical-align: middle; }
            .row-even { background-color: #1e1e2e; }
            .row-odd { background-color: #313244; }
            
            .time-col { width: 15%; text-align: left; }
            .time-start { color: #f9e2af; font-weight: bold; font-size: 16px; }
            .time-end { color: #a6adc8; font-size: 12px; }
            
            .subj-col { width: 65%; text-align: left; }
            .subj-link { color: #89b4fa; text-decoration: none; font-size: 16px; font-weight: bold; }
            .topic { color: #a6adc8; font-size: 13px; font-style: italic; display: block; margin-top: 4px; }
            .note-badge { color: #f38ba8; font-size: 12px; font-weight: bold; margin-left: 8px; }
            
            .marks-col { width: 20%; text-align: right; white-space: nowrap; }
            .mark-box { padding: 4px 8px; border-radius: 6px; font-weight: bold; font-size: 15px; border: 1px solid; margin-left: 5px; background-color: #181825; }
            .mark-green { color: #a6e3a1; border-color: #a6e3a1; }
            .mark-yellow { color: #f9e2af; border-color: #f9e2af; }
            .mark-red { color: #f38ba8; border-color: #f38ba8; }
            .mark-weight { color: #6c7086; font-size: 10px; margin-left: 2px; }
        </style>
        \"\"\"
        
        html = css + f"<h2>📅 {self.selected_date.strftime('%d.%m.%Y')}</h2>"
        html += "<div class='subtitle'>Нажмите на любой предмет, чтобы добавить заметку к нему.</div>"
        
        if not lessons:
            html += "<h3 style='text-align: center; color: #a6adc8; margin-top: 50px;'>Нет уроков в этот день 🎉</h3>"
            self.schedule_view.setHtml(html)
            return
            
        html += "<table>"
        for i, lesson in enumerate(lessons):
            b_time = lesson.get('begin_time', '')
            e_time = lesson.get('end_time', '')
            
            subject = lesson.get('subject_name')
            if not subject:
                subject = lesson.get('group_name', 'Без названия')
                if "Шкул" in subject or "(" in subject:
                    parts = subject.split('(')
                    if len(parts) > 1:
                        subject = parts[1].replace(')', '').strip()
            
            topic = lesson.get('lesson_name') or ""
            if topic:
                topic = f"<br><span class='topic'>{topic.strip()}</span>"
                
            row_class = "row-even" if i % 2 == 0 else "row-odd"
            icon = "📚" if lesson.get('lesson_education_type') != 'AE' else "🏃"
            
            has_note = database.get_note(date_str, subject)
            note_indicator = "<span class='note-badge'>📝 Заметка</span>" if has_note else ""
            
            # Оценки (справа)
            marks_html = ""
            marks = self.week_marks.get(f"{date_str}_{subject}", [])
            for m in marks:
                val = str(m['val'])
                weight = m['weight']
                mark_class = "mark-green"
                if val == "3": mark_class = "mark-yellow"
                elif val in ["2", "1"]: mark_class = "mark-red"
                
                weight_str = f"<sub class='mark-weight'>x{weight}</sub>" if int(weight) > 1 else ""
                marks_html += f"<span class='mark-box {mark_class}'>{val}{weight_str}</span>"

            subject_encoded = urllib.parse.quote(subject)
            link = f"note://{date_str}/{subject_encoded}"

            html += f\"\"\"
            <tr class='{row_class}'>
                <td class='time-col'>
                    <div class='time-start'>{b_time}</div>
                    <div class='time-end'>{e_time}</div>
                </td>
                <td class='subj-col'>
                    <a href='{link}' class='subj-link'>{icon} {subject}</a>{note_indicator}{topic}
                </td>
                <td class='marks-col'>
                    {marks_html}
                </td>
            </tr>
            \"\"\"
        html += "</table>"
        self.schedule_view.setHtml(html)

"""

new_content = re.sub(old_method_pattern, new_method, content, flags=re.DOTALL)

with open("main.py", "w", encoding="utf-8") as f:
    f.write(new_content)
print("Render refactored with CSS")
