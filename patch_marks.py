import re

with open("main.py", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Add self.week_marks to PlannerApp.__init__
content = content.replace("self.week_data = {}", "self.week_data = {}\n        self.week_marks = {}")

# 2. Modify fetch_week_schedule
old_fetch = """        data, err = self.api.get_schedule(dates_str)
        if err:
            self.log_msg(f"[-] Ошибка: {err}", "#f38ba8")
            self.schedule_view.setHtml(f"<h3 style='color: #f38ba8; text-align: center; margin-top: 100px;'>Ошибка загрузки</h3><p style='text-align: center;'>{err}</p>")
        else:
            self.log_msg("[+] Расписание успешно загружено", "#a6e3a1")
            self.week_data = {}
            if data and 'payload' in data:
                for day in data['payload']:
                    self.week_data[day.get('date')] = day
            
            self.render_schedule()"""

new_fetch = """        data, err = self.api.get_schedule(dates_str)
        if err:
            self.log_msg(f"[-] Ошибка: {err}", "#f38ba8")
            self.schedule_view.setHtml(f"<h3 style='color: #f38ba8; text-align: center; margin-top: 100px;'>Ошибка загрузки</h3><p style='text-align: center;'>{err}</p>")
            return

        # Загружаем еще и оценки за эту неделю
        mon_str = week_dates[0].strftime("%Y-%m-%d")
        sun_str = week_dates[-1].strftime("%Y-%m-%d")
        marks_data, marks_err = self.api.get_marks(mon_str, sun_str)
        
        self.log_msg("[+] Расписание и оценки успешно загружены", "#a6e3a1")
        self.week_data = {}
        if data and 'payload' in data:
            for day in data['payload']:
                self.week_data[day.get('date')] = day
                
        self.week_marks = {}
        if marks_data:
            for m in marks_data:
                d = m.get('date')
                subj = m.get('subject_name')
                val = m.get('value')
                weight = m.get('weight', 1)
                key = f"{d}_{subj}"
                if key not in self.week_marks:
                    self.week_marks[key] = []
                self.week_marks[key].append({'val': val, 'weight': weight})
        
        self.render_schedule()"""

content = content.replace(old_fetch, new_fetch)

# 3. Modify render_schedule to show marks
old_render = """            has_note = database.get_note(date_str, subject)
            note_indicator = "<span style='color: #f38ba8; font-size: 12px;'> 📝(Есть заметка)</span>" if has_note else ""

            subject_encoded = urllib.parse.quote(subject)
            link = f"note://{date_str}/{subject_encoded}"

            html += f\"\"\"
            <tr style='background-color: {bg_color}; border-bottom: 1px solid #45475a;'>
                <td width='15%' style='color: #f9e2af; font-weight: bold; font-size: 16px; vertical-align: top;'>{b_time}<br><span style='font-size: 12px; color: #a6adc8;'>{e_time}</span></td>
                <td width='85%' style='color: #cdd6f4; font-size: 16px; vertical-align: top;'>
                    <a href='{link}' style='color: #89dceb; text-decoration: none;'><b>{icon} {subject}</b></a>{note_indicator}{topic}
                </td>
            </tr>
            \"\"\""""

new_render = """            has_note = database.get_note(date_str, subject)
            note_indicator = "<span style='color: #f38ba8; font-size: 12px;'> 📝(Заметка)</span>" if has_note else ""
            
            # Оценки
            marks_html = ""
            marks = self.week_marks.get(f"{date_str}_{subject}", [])
            for m in marks:
                val = str(m['val'])
                weight = m['weight']
                color = "#a6e3a1" # Green for 5, 4
                if val == "3": color = "#f9e2af" # Yellow
                elif val in ["2", "1"]: color = "#f38ba8" # Red
                
                weight_str = f"<sub style='color:#6c7086; font-size:9px;'>x{weight}</sub>" if int(weight) > 1 else ""
                marks_html += f"<span style='background-color: #181825; color: {color}; padding: 2px 6px; border-radius: 4px; font-weight: bold; margin-left: 8px; border: 1px solid {color};'>{val}{weight_str}</span>"

            subject_encoded = urllib.parse.quote(subject)
            link = f"note://{date_str}/{subject_encoded}"

            html += f\"\"\"
            <tr style='background-color: {bg_color}; border-bottom: 1px solid #45475a;'>
                <td width='15%' style='color: #f9e2af; font-weight: bold; font-size: 16px; vertical-align: top;'>{b_time}<br><span style='font-size: 12px; color: #a6adc8;'>{e_time}</span></td>
                <td width='85%' style='color: #cdd6f4; font-size: 16px; vertical-align: top;'>
                    <a href='{link}' style='color: #89dceb; text-decoration: none;'><b>{icon} {subject}</b></a>{marks_html}{note_indicator}{topic}
                </td>
            </tr>
            \"\"\""""

content = content.replace(old_render, new_render)

with open("main.py", "w", encoding="utf-8") as f:
    f.write(content)
print("Patched marks into UI")
