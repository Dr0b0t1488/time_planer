import network
import time
import urequests
import ujson

# --- НАСТРОЙКИ ---
WIFI_SSID = "YOUR_WIFI_NAME"
WIFI_PASS = "YOUR_WIFI_PASSWORD"
BOT_TOKEN = "YOUR_TELEGRAM_BOT_TOKEN"
PC_IP = "192.168.1.100"  # Впишите сюда локальный IP вашего компьютера
# -----------------

queue = []
update_id = 0

def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Подключение к Wi-Fi...")
        wlan.connect(WIFI_SSID, WIFI_PASS)
        while not wlan.isconnected():
            time.sleep(1)
    print("Wi-Fi подключен! IP:", wlan.ifconfig()[0])

def send_to_pc(note_data):
    try:
        url = f"http://{PC_IP}:8080/sync"
        headers = {'Content-Type': 'application/json'}
        response = urequests.post(url, data=ujson.dumps(note_data), headers=headers)
        if response.status_code == 200:
            response.close()
            return True
        response.close()
    except Exception as e:
        print("ПК не отвечает (выключен или закрыта программа).")
    return False

def get_updates():
    global update_id
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates?offset={update_id}&timeout=10"
    try:
        r = urequests.get(url)
        data = r.json()
        r.close()
        
        if data.get("ok"):
            for result in data["result"]:
                update_id = result["update_id"] + 1
                message = result.get("message", {})
                text = message.get("text", "")
                chat_id = message.get("chat", {}).get("id")
                
                if text:
                    process_message(text, chat_id)
    except Exception as e:
        print("Ошибка связи с Telegram:", e)

def process_message(text, chat_id):
    # Ожидаем формат: ГГГГ-ММ-ДД|Предмет|Текст заметки
    # Пример: 2026-09-22|Алгебра|Сделать номер 5
    try:
        parts = text.split("|")
        if len(parts) >= 3:
            note_data = {
                "date": parts[0].strip(),
                "subject": parts[1].strip(),
                "note": parts[2].strip()
            }
            queue.append(note_data)
            send_tg_message(chat_id, "✅ Принято! Отправляю на ПК...")
        else:
            send_tg_message(chat_id, "⚠️ Ошибка формата. Используйте:\nГГГГ-ММ-ДД|Предмет|Текст")
    except Exception:
        pass

def send_tg_message(chat_id, text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": chat_id, "text": text}
    try:
        r = urequests.post(url, json=payload)
        r.close()
    except:
        pass

connect_wifi()
print("Бот запущен. Жду сообщений...")

while True:
    # 1. Проверяем новые сообщения в ТГ
    get_updates()
    
    # 2. Пытаемся скинуть очередь на ПК
    if len(queue) > 0:
        print(f"В очереди {len(queue)} заметок. Пытаюсь отправить на ПК...")
        # Берем первую заметку
        success = send_to_pc(queue[0])
        if success:
            print("Успешно отправлено!")
            queue.pop(0) # Удаляем из оперативной памяти
            
    time.sleep(3)
