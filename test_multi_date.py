import database, mesh_api, datetime
headers = database.get_headers()
api = mesh_api.MeshAPI(headers)
api.test_connection()
dates = "2026-09-22,2026-09-23,2026-09-24"
data, err = api.get_schedule(dates)
if err:
    print("Error:", err)
else:
    print(f"Got {len(data.get('payload', []))} days")
