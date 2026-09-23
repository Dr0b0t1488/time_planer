import database, mesh_api, datetime
headers = database.get_headers()
api = mesh_api.MeshAPI(headers)
api.test_connection()

# Fetch past 14 days
today = datetime.datetime.now()
dates = []
for i in range(-14, 0):
    dates.append((today + datetime.timedelta(days=i)).strftime("%Y-%m-%d"))

data, err = api.get_schedule(",".join(dates))
if err:
    print("Error:", err)
else:
    for day in data.get('payload', []):
        for lesson in day.get('lessons', []):
            eval_data = lesson.get('marks') or lesson.get('evaluation') or lesson.get('marks_values')
            if eval_data:
                print(f"{day['date']} | {lesson.get('subject_name')} | EVAL: {eval_data}")
