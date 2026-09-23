import database, mesh_api, datetime, json
headers = database.get_headers()
api = mesh_api.MeshAPI(headers)
api.test_connection()
data, err = api.get_schedule("2026-09-08,2026-09-09,2026-09-10,2026-09-11")
if data and data.get('payload'):
    for day in data['payload']:
        for lesson in day.get('lessons', []):
            print(json.dumps(lesson, indent=2, ensure_ascii=False))
            break # just dump one lesson per day
