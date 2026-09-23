import database, mesh_api, datetime, json
import requests
headers = database.get_headers()
api = mesh_api.MeshAPI(headers)
api.test_connection()

# Try without /short
url = f"https://school.mos.ru/api/family/web/v1/schedule?student_id={api.student_id}&date=2026-09-08"
res = requests.get(url, headers=api.headers)
print("FULL SCHEDULE STATUS:", res.status_code)
if res.status_code == 200:
    print(res.json().keys())
    
# Try marks endpoint
url_marks = f"https://school.mos.ru/api/family/web/v1/marks?student_id={api.student_id}&from=2026-09-01&to=2026-09-22"
res_marks = requests.get(url_marks, headers=api.headers)
print("MARKS STATUS:", res_marks.status_code)
if res_marks.status_code == 200:
    marks_data = res_marks.json()
    if isinstance(marks_data, dict):
        print(marks_data.keys())
    elif isinstance(marks_data, list):
        print("Got list of marks, length:", len(marks_data))
        if len(marks_data) > 0:
            print(marks_data[0])
