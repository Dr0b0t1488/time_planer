import re

with open("main.py", "r", encoding="utf-8") as f:
    content = f.read()

old_render = r"    def render_schedule\(self\):.*?(?=    def on_link_clicked)"
new_render = """    def render_schedule(self):
        date_str = self.selected_date.strftime("%Y-%m-%d")
        day_data = self.week_data.get(date_str, {})
        lessons = day_data.get('lessons', [])
        
        # Обязательно сортируем уроки по времени!
        lessons.sort(key=lambda x: x.get('begin_time', '00:00'))
        
        html = f\"\"\"
        <!DOCTYPE html>
        <html>
        <head>
        <style>
            body {{
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
                background-color: transparent;
                color: #1D1D1F;
                margin: 0; padding: 10px;
                animation: fadeIn 0.4s ease-out;
            }}
            @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: translateY(0); }} }}
            
            h2 {{ color: #1D1D1F; margin: 0 0 5px 5px; font-weight: 800; font-size: 24px; }}
            .subtitle {{ color: #86868B; margin: 0 0 20px 5px; font-size: 14px; }}
            
            .card {{
                background: white;
                border-radius: 16px;
                padding: 16px 20px;
                margin-bottom: 12px;
                box-shadow: 0 4px 14px rgba(0,0,0,0.04);
                display: flex;
                align-items: center;
                text-decoration: none;
                color: inherit;
                transition: transform 0.2s ease, box-shadow 0.2s ease;
                cursor: pointer;
            }}
            .card:hover {{
                transform: translateY(-3px);
                box-shadow: 0 8px 24px rgba(0,0,0,0.08);
            }}
            
            .time-col {{ width: 70px; flex-shrink: 0; border-right: 2px solid #F5F5F7; padding-right: 15px; margin-right: 15px; text-align: right; }}
            .time-start {{ font-size: 18px; font-weight: 800; color: #007AFF; }}
            .time-end {{ font-size: 13px; font-weight: 600; color: #86868B; margin-top: 4px; }}
            
            .info-col {{ flex-grow: 1; }}
            .subject-wrapper {{ display: flex; align-items: center; gap: 8px; }}
            .subject {{ font-size: 17px; font-weight: 700; color: #1D1D1F; }}
            .topic {{ font-size: 14px; color: #86868B; margin-top: 4px; line-height: 1.4; }}
            
            .marks-col {{ flex-shrink: 0; display: flex; gap: 6px; margin-left: 15px; }}
            .mark {{ padding: 6px 12px; border-radius: 8px; font-weight: 800; font-size: 16px; display: flex; align-items: baseline; }}
            .mark-5 {{ background: #E4F8EA; color: #34C759; }}
            .mark-4 {{ background: #E4F8EA; color: #34C759; }}
            .mark-3 {{ background: #FFF4E5; color: #FF9500; }}
            .mark-2 {{ background: #FFEBE9; color: #FF3B30; }}
            .mark-1 {{ background: #FFEBE9; color: #FF3B30; }}
            .weight {{ font-size: 11px; opacity: 0.7; margin-left: 2px; font-weight: 600; }}
            
            .note-badge {{ background: #E5F0FF; color: #007AFF; font-size: 12px; padding: 3px 8px; border-radius: 6px; font-weight: 700; }}
            
            /* СТИЛИ ДЛЯ ПЕРЕМЕН */
            .break-card {{
                display: flex;
                align-items: center;
                gap: 10px;
                margin: 0px 20px 12px 105px;
                padding: 10px 16px;
                border-radius: 12px;
                border: 2px dashed #D1D1D6;
                color: #86868B;
                font-size: 14px;
                font-weight: 600;
                text-decoration: none;
                transition: all 0.2s ease;
                cursor: pointer;
            }}
            .break-card:hover {{
                border-color: #007AFF;
                color: #007AFF;
                background-color: #F5F9FF;
                transform: translateX(5px);
            }}
        </style>
        </head>
        <body>
            <h2>📅 {self.selected_date.strftime('%d.%m.%Y')}</h2>
            <div class='subtitle'>Нажмите на любой предмет или перемену, чтобы добавить заметки</div>
        \"\"\"
        
        if not lessons:
            html += "<div style='text-align: center; color: #86868B; margin-top: 60px; font-size: 18px; font-weight: 600;'>🎉 Нет уроков в этот день!</div>"
        else:
            for i, lesson in enumerate(lessons):
                b_time = lesson.get('begin_time', '')
                e_time = lesson.get('end_time', '')
                
                subject = lesson.get('subject_name') or lesson.get('group_name', 'Без названия')
                if "Шкул" in subject or "(" in subject:
                    parts = subject.split('(')
                    if len(parts) > 1: subject = parts[1].replace(')', '').strip()
                
                topic = lesson.get('lesson_name') or ""
                topic_html = f"<div class='topic'>{topic.strip()}</div>" if topic else ""
                
                icon = "📚" if lesson.get('lesson_education_type') != 'AE' else "🏃"
                
                has_note = database.get_note(date_str, subject)
                note_html = "<span class='note-badge'>📝 Заметка</span>" if has_note else ""
                
                marks_html = ""
                marks = self.week_marks.get(f"{date_str}_{subject}", [])
                for m in marks:
                    val = str(m['val'])
                    weight = m['weight']
                    cls = f"mark-{val}" if val in ["5", "4", "3", "2", "1"] else "mark-5"
                    w_html = f"<span class='weight'>x{weight}</span>" if int(weight) > 1 else ""
                    marks_html += f"<div class='mark {cls}'>{val}{w_html}</div>"

                subject_encoded = urllib.parse.quote(subject)
                link = f"note://{date_str}/{subject_encoded}"

                html += f\"\"\"
                <a href='{link}' class='card'>
                    <div class='time-col'>
                        <div class='time-start'>{b_time}</div>
                        <div class='time-end'>{e_time}</div>
                    </div>
                    <div class='info-col'>
                        <div class='subject-wrapper'>
                            <span class='subject'>{icon} {subject}</span>
                            {note_html}
                        </div>
                        {topic_html}
                    </div>
                    <div class='marks-col'>
                        {marks_html}
                    </div>
                </a>
                \"\"\"
                
                # Добавляем перемену (если есть следующий урок)
                if i < len(lessons) - 1:
                    next_lesson = lessons[i+1]
                    next_b_time = next_lesson.get('begin_time', '')
                    
                    if e_time and next_b_time:
                        try:
                            t1 = datetime.strptime(e_time, "%H:%M")
                            t2 = datetime.strptime(next_b_time, "%H:%M")
                            diff_minutes = int((t2 - t1).total_seconds() / 60)
                            
                            if diff_minutes > 0:
                                break_subj = f"Перемена {e_time} - {next_b_time}"
                                break_encoded = urllib.parse.quote(break_subj)
                                break_link = f"note://{date_str}/{break_encoded}"
                                
                                has_break_note = database.get_note(date_str, break_subj)
                                break_note_html = "<span class='note-badge'>📝</span>" if has_break_note else ""
                                
                                html += f\"\"\"
                                <a href='{break_link}' class='break-card'>
                                    <span>☕ Перемена: <b>{diff_minutes} мин.</b></span>
                                    {break_note_html}
                                </a>
                                \"\"\"
                        except Exception:
                            pass

        html += "</body></html>"
        self.schedule_view.setHtml(html)

"""

new_content = re.sub(old_render, new_render, content, flags=re.DOTALL)

with open("main.py", "w", encoding="utf-8") as f:
    f.write(new_content)
print("Breaks added!")
