# monitor_temp.py — 노트북에서 실행 (모니터링: 실제로 어떤 값이 오는지 확인)
import json
import time
from collections import deque
from datetime import datetime
import paho.mqtt.client as mqtt
import os

BROKER = "192.168.20.60"   # ri-b(브로커)의 실제 IP
TOPIC = "temp"
WINDOW = 100               # 통계에 사용할 최근 값의 개수

count = 0                       # 받은 메시지 수
last_recv = None                # 직전 메시지를 받은 시각 (간격 계산용)
temps = deque(maxlen=WINDOW)    # 최근 cpu_temp 값만 유지 (가득 차면 오래된 값부터 자동 삭제)

# 화면 지우고 다시 출력
def clear():
    os.system("cls" if os.name == "nt" else "clear")   # Windows는 cls

# 브로커에 접속되면 실행됨
def on_connect(client, userdata, flags, reason_code, properties):
    print("브로커 접속 완료:", reason_code)
    client.subscribe(TOPIC)

# 메시지가 도착하면 실행됨
def on_message(client, userdata, msg):
    global count, last_recv
    count += 1
    now = time.monotonic()
    gap = f"{now - last_recv:.3f}초" if last_recv is not None else "-"
    last_recv = now

    clear()
    print(f"\n===== 메시지 #{count}  (수신 {datetime.now().strftime('%H:%M:%S.%f')[:-3]}) =====")
    print(f"토픽 : {msg.topic}")
    print(f"QoS  : {msg.qos}   retain: {msg.retain}")
    print(f"간격 : 직전 메시지와 {gap}")

    # 네트워크로 실제로 들어온 원본 (bytes)
    print(f"원본 : {msg.payload!r}  ({len(msg.payload)} bytes)")

    # bytes → str → dict 변환 결과
    try:
        text = msg.payload.decode()
        data = json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        print(f"변환 실패: {type(e).__name__}: {e}")
        return

    print("변환 : bytes → str → dict")
    if not isinstance(data, dict):
        print(f"JSON이지만 객체가 아닙니다: {type(data).__name__} = {data!r}")
        return

    # 항목별 이름, 타입, 값
    for key, value in data.items():
        print(f"  {key:<10} {type(value).__name__:<6} {value!r}")

    # 온도 값 통계
    temp = data.get("cpu_temp")
    if isinstance(temp, (int, float)):
        temps.append(temp)
        print(f"통계 : 최근 {len(temps)}개 기준  최소 {min(temps):.1f} / "
              f"최대 {max(temps):.1f} / 평균 {sum(temps) / len(temps):.1f}")
    else:
        print("주의 : cpu_temp 항목이 없거나 숫자가 아닙니다.")

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message

client.connect(BROKER, 1883)
client.loop_forever()   # Ctrl+C로 종료
