from flask import Flask, render_template, request
import subprocess
import threading
import time

app = Flask(__name__)

def run_command(cmd):
    """Shell-Befehl ausführen und Ausgabe zurückgeben."""
    try:
        return subprocess.check_output(cmd, shell=True, stderr=subprocess.STDOUT).decode()
    except subprocess.CalledProcessError as e:
        return e.output.decode()

def connect_to_wifi(ssid, password, fallback_ap=True):
    """Verbindet das Pi über NetworkManager zu einem WLAN, fallback auf AP nach 30s."""
    # Bestehende Verbindung entfernen, falls vorhanden
    run_command(f"nmcli connection delete '{ssid}' || true")
    
    # Neue WiFi-Verbindung erstellen und aktivieren
    run_command(f"nmcli device wifi connect '{ssid}' password '{password}' ifname wlan0")
    
    timeout = 30
    for _ in range(timeout):
        status = run_command("nmcli -t -f ACTIVE,SSID dev wifi | grep '^yes:'")
        if status.strip() == f"yes:{ssid}":
            print(f"Connected to WiFi '{ssid}'")
            return True
        time.sleep(1)
    
    if fallback_ap:
        print("WiFi-Verbindung fehlgeschlagen, starte AP Mode...")
        setup_ap_mode("RaspberryPi", "raspberry")
    return False

def setup_ap_mode(ssid, password):
    """Startet einen Access Point via NetworkManager."""
    # Existierende AP-Verbindung entfernen
    run_command(f"nmcli connection delete '{ssid}' || true")
    # AP erstellen
    """Verbindet das Pi über NetworkManager zu einem WLAN, fallback auf AP nach 30s."""
    # Bestehende Verbindung entfernen, falls vorhanden
    run_command(f"nmcli connection delete '{ssid}' || true")

    # Neue WiFi-Verbindung erstellen und aktivieren
    run_command(f"sudo nmcli connection add type wifi ifname wlan0 con-name ap_{ssid} autoconnect yes \
        ssid {ssid} \
        802-11-wireless.mode ap \
        802-11-wireless.band bg \
        ipv4.method shared ipv4.address 192.168.2.1/24 \
        wifi-sec.key-mgmt wpa-psk \
        wifi-sec.pairwise ccmp \
        wifi-sec.proto rsn \
        wifi-sec.psk {password}")
    print(f"Access Point '{ssid}' aktiv.")

@app.route("/", methods=["GET", "POST"])
def index():
    message = ""
    error = False
    mode = "ap"
    
    if request.method == "POST":
        mode = request.form.get("mode")
        ssid = request.form.get("ssid")
        password = request.form.get("password")
        password_confirm = request.form.get("password_confirm")
        
        if password != password_confirm:
            message = "Passwords do not match!"
            error = True
        else:
            if mode == "ap":
                setup_ap_mode(ssid, password)
                message = f"Access Point '{ssid}' gestartet."
            elif mode == "client":
                threading.Thread(target=connect_to_wifi, args=(ssid, password)).start()
                message = f"Verbindung zu WiFi '{ssid}' wird hergestellt (30s Timeout Fallback auf AP)."
    
    return render_template("index.html", message=message, error=error, mode=mode)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
