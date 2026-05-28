import RPi.GPIO as GPIO
import time
import requests

# ==============================
# GPIO 腳位設定（BCM 編號）
# ==============================

# 超音波感測器 A
TRIG_A = 20
ECHO_A = 21

# 超音波感測器 B
TRIG_B = 23
ECHO_B = 24

# LED 燈
LED_A_GREEN = 6    # 車位 A 空位（綠）
LED_A_RED   = 13   # 車位 A 占用（紅）
LED_B_GREEN = 19   # 車位 B 空位（綠）
LED_B_RED   = 26   # 車位 B 占用（紅）

# ==============================
# 系統設定
# ==============================
THRESHOLD = 10        # 小於 10 cm 判定為已占用
SERVER_URL = "http://127.0.0.1:5000/update"

# ==============================
# GPIO 初始化
# ==============================
GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)

# 超音波
GPIO.setup(TRIG_A, GPIO.OUT)
GPIO.setup(ECHO_A, GPIO.IN)
GPIO.setup(TRIG_B, GPIO.OUT)
GPIO.setup(ECHO_B, GPIO.IN)

# LED
GPIO.setup(LED_A_GREEN, GPIO.OUT)
GPIO.setup(LED_A_RED,   GPIO.OUT)
GPIO.setup(LED_B_GREEN, GPIO.OUT)
GPIO.setup(LED_B_RED,   GPIO.OUT)

# ==============================
# LED 控制
# ==============================
def update_led(slot, status):
    """根據車位狀態更新 LED"""
    if slot == "A":
        if status == "occupied":
            GPIO.output(LED_A_GREEN, GPIO.LOW)
            GPIO.output(LED_A_RED,   GPIO.HIGH)
        else:
            GPIO.output(LED_A_GREEN, GPIO.HIGH)
            GPIO.output(LED_A_RED,   GPIO.LOW)

    elif slot == "B":
        if status == "occupied":
            GPIO.output(LED_B_GREEN, GPIO.LOW)
            GPIO.output(LED_B_RED,   GPIO.HIGH)
        else:
            GPIO.output(LED_B_GREEN, GPIO.HIGH)
            GPIO.output(LED_B_RED,   GPIO.LOW)

# ==============================
# 超音波測距
# ==============================
def get_distance(trig, echo):
    """量測指定腳位的超音波距離（cm）"""
    GPIO.output(trig, False)
    time.sleep(0.05)

    GPIO.output(trig, True)
    time.sleep(0.00001)
    GPIO.output(trig, False)

    pulse_start = None
    pulse_end = None
    timeout_start = time.time()

    while GPIO.input(echo) == 0:
        pulse_start = time.time()
        if pulse_start - timeout_start > 0.03:
            return None

    timeout_start = time.time()

    while GPIO.input(echo) == 1:
        pulse_end = time.time()
        if pulse_end - timeout_start > 0.03:
            return None

    if pulse_start is None or pulse_end is None:
        return None

    distance = round((pulse_end - pulse_start) * 17150, 2)
    return distance

def get_average_distance(trig, echo, samples=5):
    """取多次平均值，過濾雜訊"""
    readings = []

    for _ in range(samples):
        d = get_distance(trig, echo)

        if d is not None and 2 <= d <= 100:
            readings.append(d)

        time.sleep(0.05)

    if not readings:
        return None

    return round(sum(readings) / len(readings), 2)

# ==============================
# 傳送資料到 Server
# ==============================
def send_to_server(slot, status, distance):
    data = {
        "slot": slot,
        "status": status,
        "distance": distance
    }

    try:
        requests.post(SERVER_URL, json=data, timeout=2)
    except Exception:
        print(f"[警告] 無法傳送車位 {slot} 資料，請確認 server.py 是否執行中")

# ==============================
# 初始狀態：兩個車位皆顯示空位
# ==============================
update_led("A", "empty")
update_led("B", "empty")

# ==============================
# 主迴圈
# ==============================
try:
    while True:
        # --- 車位 A ---
        dist_a = get_average_distance(TRIG_A, ECHO_A)

        if dist_a is not None:
            status_a = "occupied" if dist_a < THRESHOLD else "empty"
            update_led("A", status_a)
            send_to_server("A", status_a, dist_a)
            print(f"車位 A：{dist_a} cm → {status_a}")
        else:
            print("車位 A：讀取失敗")

        # --- 車位 B ---
        dist_b = get_average_distance(TRIG_B, ECHO_B)

        if dist_b is not None:
            status_b = "occupied" if dist_b < THRESHOLD else "empty"
            update_led("B", status_b)
            send_to_server("B", status_b, dist_b)
            print(f"車位 B：{dist_b} cm → {status_b}")
        else:
            print("車位 B：讀取失敗")

        time.sleep(1)

except KeyboardInterrupt:
    print("\n程式結束，清理 GPIO...")
    GPIO.cleanup()