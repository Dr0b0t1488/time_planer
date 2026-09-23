import requests
from datetime import datetime

class MeshAPI:
    def __init__(self, headers):
        self.headers = headers
        if "User-Agent" not in self.headers:
            self.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        if "Origin" not in self.headers:
            self.headers["Origin"] = "https://school.mos.ru"
        self.student_id = None

    def test_connection(self):
        url = "https://school.mos.ru/api/family/web/v1/profile"
        try:
            res = requests.get(url, headers=self.headers, timeout=5)
            if res.status_code == 200:
                data = res.json()
                if data.get('children'):
                    self.student_id = data['children'][0]['id']
                elif data.get('profile', {}).get('id'):
                    self.student_id = data['profile']['id']
                return True, "Успешно!"
            else:
                url_sess = "https://school.mos.ru/api/family/web/v1/sessions"
                res_sess = requests.get(url_sess, headers=self.headers, timeout=5)
                if res_sess.status_code == 200:
                    return True, "Успешно (sessions)!"
                return False, f"Ошибка {res.status_code}: {res.text[:100]}"
        except Exception as e:
            return False, f"Ошибка соединения: {e}"

    def get_schedule(self, dates_str):
        student_param = f"student_id={self.student_id}&" if self.student_id else ""
        url = f"https://school.mos.ru/api/family/web/v1/schedule/short?{student_param}dates={dates_str}"
        try:
            res = requests.get(url, headers=self.headers, timeout=5)
            if res.status_code == 200:
                return res.json(), None
            return None, f"Ошибка {res.status_code}: {res.text[:100]}"
        except Exception as e:
            return None, str(e)
            
    def get_marks(self, from_date, to_date):
        if not self.student_id: return None, "Нет ID студента"
        url = f"https://school.mos.ru/api/family/web/v1/marks?student_id={self.student_id}&from={from_date}&to={to_date}"
        try:
            res = requests.get(url, headers=self.headers, timeout=5)
            if res.status_code == 200:
                return res.json().get('payload', []), None
            return None, f"Ошибка {res.status_code}: {res.text[:100]}"
        except Exception as e:
            return None, str(e)
