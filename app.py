# PyFlow CI automated pipeline

from flask import Flask, render_template, request, redirect, url_for
import sqlite3
import requests
import time
import webbrowser
import threading
from datetime import datetime

app = Flask(__name__)

DATABASE = "services.db"


def get_db_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection

def init_db():
    connection = get_db_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            url TEXT NOT NULL,
            status TEXT DEFAULT 'Not Checked',
            response_time REAL DEFAULT 0,
            status_code INTEGER DEFAULT 0,
            last_checked TEXT DEFAULT 'Never'
        )
    """)

    connection.commit()
    connection.close()


init_db()



def check_service(service_id):
    connection = get_db_connection()

    service = connection.execute(
        "SELECT * FROM services WHERE id = ?",
        (service_id,)
    ).fetchone()

    if not service:
        connection.close()
        return

    try:
        start_time = time.time()

        response = requests.get(
            service["url"],
            timeout=5
        )

        response_time = round(
            (time.time() - start_time) * 1000,
            2
        )

        if response.status_code < 400:
            status = "UP"
        else:
            status = "DOWN"

        status_code = response.status_code

    except requests.RequestException:
        status = "DOWN"
        response_time = 0
        status_code = 0

    last_checked = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    connection.execute("""
        UPDATE services
        SET status = ?,
            response_time = ?,
            status_code = ?,
            last_checked = ?
        WHERE id = ?
    """, (
        status,
        response_time,
        status_code,
        last_checked,
        service_id
    ))

    connection.commit()
    connection.close()


@app.route("/")
def home():

    connection = get_db_connection()

    services = connection.execute(
        "SELECT * FROM services ORDER BY id DESC"
    ).fetchall()

    total = len(services)

    healthy = sum(
        1 for service in services
        if service["status"] == "UP"
    )

    down = sum(
        1 for service in services
        if service["status"] == "DOWN"
    )

    connection.close()

    return render_template(
        "index.html",
        services=services,
        total=total,
        healthy=healthy,
        down=down
    )


@app.route("/add", methods=["POST"])
def add_service():

    name = request.form["name"].strip()
    url = request.form["url"].strip()

    if not url.startswith(("http://", "https://")):
        return "Please enter a valid HTTP/HTTPS URL.", 400

    connection = get_db_connection()

    cursor = connection.execute("""
        INSERT INTO services (name, url)
        VALUES (?, ?)
    """, (name, url))

    service_id = cursor.lastrowid

    connection.commit()
    connection.close()

    check_service(service_id)

    return redirect(url_for("home"))


@app.route("/check/<int:service_id>")
def check(service_id):

    check_service(service_id)

    return redirect(url_for("home"))


@app.route("/check-all")
def check_all():

    connection = get_db_connection()

    services = connection.execute(
        "SELECT id FROM services"
    ).fetchall()

    connection.close()

    for service in services:
        check_service(service["id"])

    return redirect(url_for("home"))


@app.route("/delete/<int:service_id>", methods=["POST"])
def delete_service(service_id):

    connection = get_db_connection()

    connection.execute(
        "DELETE FROM services WHERE id = ?",
        (service_id,)
    )

    connection.commit()
    connection.close()

    return redirect(url_for("home"))


@app.route("/health")
def health():

    return {
        "application": "PyFlow",
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }


if __name__ == "__main__":

    threading.Timer(
        1.5,
        lambda: webbrowser.open("http://127.0.0.1:5000")
    ).start()

    app.run(
        host="0.0.0.0",
        port=5000
    )