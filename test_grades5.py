import database, mesh_api, datetime, json
import requests
headers = database.get_headers()
api = mesh_api.MeshAPI(headers)
api.test_connection()

url = f"https://school.mos.ru/api/family/web/v1/schedule?student_id={api.student_id}&date=2026-09-08"
res = requests.get(url, headers=api.headers)
if res.status_code == 200:
    data = res.json()
    if 'activities' in data:
        for activity in data['activities']:
            if 'lesson' in activity:
                lesson = activity['lesson']
                marks = lesson.get('marks', [])
                if marks:
                    print(f"FOUND MARKS for {lesson.get('subject_name')}:", marks)
                
                evaluations = lesson.get('evaluations', [])
                if evaluations:
                    print(f"FOUND EVALUATIONS for {lesson.get('subject_name')}:", evaluations)
