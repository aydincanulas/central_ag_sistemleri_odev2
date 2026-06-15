import socket
import threading
import json
import time

HOST         = "127.0.0.1"
PORT_KAMERA  = 7000
PORT_METRO   = 7001
ESIK         = 60   # %60 üzeri kalabalıksa metrobüs gönder

musait_metrobusler = {}   # { id: socket }
aktif_gorevler = set()    # hangi duraklara zaten gönderildi

def kamera_isle(conn):
    buffer = ""
    try:
        while True:
            veri = conn.recv(1024).decode()
            if not veri:
                break
            buffer += veri
            while "\n" in buffer:
                satir, buffer = buffer.split("\n", 1)
                if satir.strip():
                    data = json.loads(satir)
                    durak   = data["durak"]
                    seviye  = data["seviye"]
                    simge   = "KIRMIZI !!!" if seviye >= ESIK else ("SARI !!" if seviye >= 40 else "YESIL !")
                    print(f"[MERKEZ] {simge} {durak:20s} → Kalabalık: %{seviye}")

                    if seviye >= ESIK and durak not in aktif_gorevler:
                        metrobus_gonder(durak, seviye)
    except:
        pass
    conn.close()

def metrobus_isle(conn):
    bus_id = None
    buffer = ""
    try:
        while True:
            veri = conn.recv(1024).decode()
            if not veri:
                break
            buffer += veri
            while "\n" in buffer:
                satir, buffer = buffer.split("\n", 1)
                if satir.strip():
                    data = json.loads(satir)
                    bus_id = data["id"]

                    if data["durum"] == "HAZIR":
                        musait_metrobusler[bus_id] = conn
                        print(f"[MERKEZ] Müsait: {bus_id}")

                    elif data["durum"] == "TESLIM":
                        durak = data["durak"]
                        aktif_gorevler.discard(durak)
                        musait_metrobusler[bus_id] = conn
                        print(f"[MERKEZ] {bus_id} → '{durak}' teslim etti.")
    except:
        pass
    if bus_id:
        musait_metrobusler.pop(bus_id, None)
    conn.close()

def metrobus_gonder(durak, seviye):
    if not musait_metrobusler:
        print(f"[MERKEZ] '{durak}' için müsait araç yok")
        return
    bus_id, conn = next(iter(musait_metrobusler.items()))
    del musait_metrobusler[bus_id]
    aktif_gorevler.add(durak)
    komut = {"komut": "GIT", "durak": durak, "seviye": seviye}
    conn.sendall((json.dumps(komut) + "\n").encode())
    print(f"[MERKEZ] {bus_id} → '{durak}' gönderildi (Kalabalık: %{seviye})")

def dinle(port, handler):
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, port))
    srv.listen(20)
    print(f"[MERKEZ] Port {port} açık")
    while True:
        conn, addr = srv.accept()
        threading.Thread(target=handler, args=(conn,), daemon=True).start()

threading.Thread(target=dinle, args=(PORT_KAMERA, kamera_isle), daemon=True).start()
threading.Thread(target=dinle, args=(PORT_METRO, metrobus_isle), daemon=True).start()

print("=" * 40)
print("  MERKEZ KONTROL SİSTEMİ ÇALIŞIYOR")
print("=" * 40)
while True:
    time.sleep(1)