from flask import Blueprint, render_template, request, send_file, session, flash, redirect, url_for
import qrcode
import io
import datetime
from bson import ObjectId
from db import qr_collection, fs

user_bp = Blueprint("user", __name__)

@user_bp.route("/")
def home():
    # If not logged in → show login/signup inside index.html
    logged_in = "username" in session
    return render_template("index.html", logged_in=logged_in)

@user_bp.route("/generate", methods=["POST"])
def generate_qr():
    if "username" not in session:
        flash("Please login first.")
        return redirect(url_for("user.home"))

    qr_type = request.form.get("qr_type")
    data = None
    file_id = None

    if qr_type == "text":
        data = request.form.get("text_data")
    elif qr_type == "url":
        data = request.form.get("url_data")
    elif qr_type == "file":
        uploaded_file = request.files["file_data"]
        if uploaded_file:
            file_id = fs.put(uploaded_file, filename=uploaded_file.filename)
            data = f"http://127.0.0.1:5000/download_file/{file_id}"

    qr = qrcode.make(data)
    img_bytes = io.BytesIO()
    qr.save(img_bytes, format="PNG")
    img_bytes.seek(0)
    qr_id = fs.put(img_bytes.getvalue(), filename="qr.png")

    qr_collection.insert_one({
        "qr_id": qr_id,
        "file_id": file_id,
        "data": data,
        "type": qr_type,
        "created_at": datetime.datetime.now(),
        "owner": session.get("username")  # track which user created it
    })

    return render_template("download.html", file_id=str(qr_id))

@user_bp.route("/get/<file_id>")
def get_qr(file_id):
    file_data = fs.get(ObjectId(file_id))
    return send_file(io.BytesIO(file_data.read()), mimetype="image/png")

@user_bp.route("/download_file/<file_id>")
def download_file(file_id):
    file_data = fs.get(ObjectId(file_id))
    return send_file(io.BytesIO(file_data.read()), download_name=file_data.filename, as_attachment=True)
