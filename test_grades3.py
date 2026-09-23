import database, mesh_api, datetime, json
headers = database.get_headers()
api = mesh_api.MeshAPI(headers)
api.test_connection()
data, err = api.get_schedule("2026-09-08,2026-09-09")
if data and data.get('payload'):
    for day in data['payload']:
        print(day.keys())
        # If there is a key like 'marks', 'evaluations', 'summaries', print it
        for k in ['marks', 'evaluations', 'grades', 'activities']:
            if k in day:
                print(f"FOUND {k}:", json.dumps(day[k], indent=2, ensure_ascii=False))
