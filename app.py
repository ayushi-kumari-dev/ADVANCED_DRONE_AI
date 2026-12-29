
from flask import Flask, render_template, jsonify, request, redirect, send_file
from datetime import datetime

import os
import uuid
import cv2

from ultralytics import YOLO
from database import get_db, create_tables
from openpyxl import Workbook
from io import BytesIO
app = Flask(__name__)
create_tables()
model = YOLO("yolov8n.pt")
# Sample drone data
drones = [
    {
        "id": 1,
        "name": "DRONE-001",
        "model": "AI Quadcopter",
        "battery": 95,
        "status": "Active",
        "altitude": 50,
        "speed": 25
    },
    {
        "id": 2,
        "name": "DRONE-002",
        "model": "Survey Drone",
        "battery": 78,
        "status": "Standby",
        "altitude": 0,
        "speed": 0
    },
    {
        "id": 3,
        "name": "DRONE-003",
        "model": "Monitoring Drone",
        "battery": 62,
        "status": "Active",
        "altitude": 80,
        "speed": 35
    }
]


@app.route("/")
def dashboard():
    conn = get_db()

    # Add missing sample drones only once
    for drone in drones:
        existing = conn.execute(
            "SELECT id FROM drones WHERE name = ?",
            (drone["name"],)
        ).fetchone()

        if existing is None:
            conn.execute(
                """INSERT INTO drones
                (name, model, battery, status)
                VALUES (?, ?, ?, ?)""",
                (
                    drone["name"],
                    drone["model"],
                    drone["battery"],
                    drone["status"]
                )
            )

    conn.commit()

    database_drones = conn.execute(
        "SELECT * FROM drones"
    ).fetchall()

    conn.close()

    total_drones = len(database_drones)

    active_drones = sum(
        1 for d in database_drones
        if d["status"] == "Active"
    )

    avg_battery = round(
        sum(d["battery"] or 0 for d in database_drones)
        / total_drones
    ) if total_drones else 0

    return render_template(
        "dashboard.html",
        drones=database_drones,
        total_drones=total_drones,
        active_drones=active_drones,
        avg_battery=avg_battery
    )

@app.route("/add-drone", methods=["GET", "POST"])
def add_drone():
    if request.method == "POST":
        name = request.form["name"]
        model_name = request.form["model"]
        battery = request.form["battery"]
        status = request.form["status"]

        conn = get_db()

        conn.execute(
            "INSERT INTO drones (name, model, battery, status) VALUES (?, ?, ?, ?)",
            (name, model_name, battery, status)
        )

        conn.commit()
        conn.close()

        return "Drone Added Successfully!"

    return render_template("add_drone.html")
@app.route("/edit-drone/<int:drone_id>", methods=["GET", "POST"])
def edit_drone(drone_id):
    conn = get_db()

    if request.method == "POST":
        name = request.form["name"]
        model_name = request.form["model"]
        battery = request.form["battery"]
        status = request.form["status"]

        conn.execute(
            """UPDATE drones
            SET name = ?, model = ?, battery = ?, status = ?
            WHERE id = ?""",
            (name, model_name, battery, status, drone_id)
        )

        conn.commit()
        conn.close()

        return redirect("/database-drones")

    drone = conn.execute(
        "SELECT * FROM drones WHERE id = ?",
        (drone_id,)
    ).fetchone()

    conn.close()

    if drone is None:
        return "Drone Not Found", 404

    return render_template("edit_drone.html", drone=drone)
@app.route("/delete-drone/<int:drone_id>", methods=["POST"])
def delete_drone(drone_id):
    conn = get_db()

    conn.execute(
        "DELETE FROM drones WHERE id = ?",
        (drone_id,)
    )

    conn.commit()
    conn.close()

    return redirect("/database-drones")

@app.route("/view-drone/<int:drone_id>")
def view_drone(drone_id):
    conn = get_db()

    drone = conn.execute(
        "SELECT * FROM drones WHERE id = ?",
        (drone_id,)
    ).fetchone()

    conn.close()

    if drone is None:
        return "Drone Not Found", 404

    return render_template("view_drone.html", drone=drone)

@app.route("/export-drones")
def export_drones():
    conn = get_db()

    saved_drones = conn.execute(
        "SELECT * FROM drones"
    ).fetchall()

    conn.close()

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Drone Records"

    sheet.append([
        "ID",
        "Drone Name",
        "Model",
        "Battery",
        "Status"
    ])

    for drone in saved_drones:
        sheet.append([
            drone["id"],
            drone["name"],
            drone["model"],
            drone["battery"],
            drone["status"]
        ])

    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="Drone_Records.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@app.route("/database-drones")
def database_drones():
    search_query = request.args.get("search", "")

    conn = get_db()

    saved_drones = conn.execute(
        """SELECT * FROM drones
        WHERE name LIKE ? OR model LIKE ?""",
        ('%' + search_query + '%', '%' + search_query + '%')
    ).fetchall()

    conn.close()

    return render_template(
        "database_drones.html",
        drones=saved_drones,
        search_query=search_query
    )

@app.route("/api/drones")
def get_drones():
    return jsonify(drones)

@app.route("/api/status")
def system_status():
    return jsonify({
        "system": "Online",
        "total_drones": len(drones),
        "last_updated": datetime.now().strftime(
            "%d-%m-%Y %H:%M:%S"
        )
    })

@app.route("/drones")
def drone_management():
    return render_template(
        "drones.html",
        drones=drones
    )

@app.route("/monitoring")
def live_monitoring():
    return render_template(
        "monitoring.html",
        drones=drones
    )

@app.route("/gps")
def gps_tracking():
    return render_template("gps.html")
@app.route("/battery")
def battery_status():
    return render_template(
        "battery.html",
        drones=drones
    )

@app.route("/flight-history")
def flight_history():

    flights = [
        {
            "id": 1,
            "drone": "DRONE-001",
            "date": "03-12-2026",
            "duration": "25 Minutes",
            "status": "Completed"
        },
        {
            "id": 2,
            "drone": "DRONE-002",
            "date": "02-12-2026",
            "duration": "18 Minutes",
            "status": "Completed"
        },
        {
            "id": 3,
            "drone": "DRONE-003",
            "date": "01-12-2026",
            "duration": "32 Minutes",
            "status": "Completed"
        }
    ]

    return render_template(
        "flight_history.html",
        flights=flights
    )


@app.route("/reports")
def reports():

    total_drones = len(drones)

    active_drones = sum(
        1 for d in drones if d["status"] == "Active"
    )

    average_battery = round(
        sum(d["battery"] for d in drones) / len(drones)
    )

    total_flights = 3
    ai_detections = 2

    return render_template(
        "reports.html",
        total_drones=total_drones,
        active_drones=active_drones,
        average_battery=average_battery,
        total_flights=total_flights,
        ai_detections=ai_detections
    )

@app.route("/ai-detection", methods=["GET", "POST"])
def ai_detection():

    detected_items = []
    image_path = None
    error = None

    if request.method == "POST":

        if "image" not in request.files:
            error = "Please select an image."

        else:
            file = request.files["image"]

            if file.filename == "":
                error = "No image selected."

            elif file.filename.rsplit(".", 1)[-1].lower() not in ["jpg", "jpeg", "png"]:
                error = "Only JPG and PNG images are allowed."

            else:
                os.makedirs("static/uploads", exist_ok=True)
                os.makedirs("static/detections", exist_ok=True)

                unique_id = uuid.uuid4().hex

                input_path = os.path.join(
                    "static/uploads",
                    unique_id + ".jpg"
                )

                output_path = os.path.join(
                    "static/detections",
                    unique_id + ".jpg"
                )

                file.save(input_path)

                results = model.predict(
                    source=input_path,
                    conf=0.25,
                    verbose=False
                )

                result = results[0]

                annotated_image = result.plot()
                cv2.imwrite(output_path, annotated_image)

                image_path = "/" + output_path.replace("\\", "/")

                if result.boxes is not None:
                    for box in result.boxes:
                        class_id = int(box.cls[0])
                        confidence = float(box.conf[0])

                        detected_items.append({
                            "name": result.names[class_id],
                            "confidence": round(confidence * 100, 2)
                        })

    return render_template(
        "ai_detection.html",
        detected_items=detected_items,
        image_path=image_path,
        error=error
    )

if __name__ == "__main__":
    app.run(debug=True)
