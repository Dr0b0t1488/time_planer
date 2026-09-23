import database, mesh_api, datetime, json
import requests
headers = database.get_headers()
api = mesh_api.MeshAPI(headers)
api.test_connection()

url_marks = f"https://school.mos.ru/api/family/web/v1/marks?student_id={api.student_id}&from=2026-09-01&to=2026-09-22"
res_marks = requests.get(url_marks, headers=api.headers)
if res_marks.status_code == 200:
    payload = res_marks.json().get('payload', [])
    print("Found marks:", len(payload))
    if len(payload) > 0:
        print(json.dumps(payload[0], indent=2, ensure_ascii=False))
