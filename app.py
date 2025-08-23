from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from bson import ObjectId
import datetime, io, qrcode
from flask import request  # make sure this is imported
import os
# DB setup
from db import qr_collection, users_collection, fs

app = Flask(__name__)
app.secret_key = "super_secret_key"   # change this in production


# ---------------- AUTH ----------------
@app.route("/signup", methods=["POST"])
def signup():
    username = request.form["username"]
    password = request.form["password"]
    role = request.form.get("role", "user")

    if users_collection.find_one({"username": username}):
        flash("Username already exists!")
        return redirect(url_for("index"))

    users_collection.insert_one({
        "username": username,
        "password_hash": generate_password_hash(password),
        "role": role
    })
    session["username"] = username
    flash("Signup successful. Welcome!")
    return redirect(url_for("index"))


@app.route("/login", methods=["POST"])
def login():
    username = request.form["username"]
    password = request.form["password"]

    user = users_collection.find_one({"username": username})
    if user and check_password_hash(user["password_hash"], password):
        session["username"] = user["username"]
        flash("Logged in successfully")
        return redirect(url_for("index"))
    flash("Invalid credentials")
    return redirect(url_for("index"))


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out")
    return redirect(url_for("index"))


# ---------------- USER ----------------
@app.route("/")
def index():
    logged_in = "username" in session
    return render_template("index.html", logged_in=logged_in)


@app.route("/generate", methods=["POST"])
def generate_qr():
    if "username" not in session:
        flash("Please login first")
        return redirect(url_for("index"))

    qr_type = request.form.get("qr_type")
    data, file_id = None, None

    if qr_type == "text":
        data = request.form.get("text_data")
    elif qr_type == "url":
        data = request.form.get("url_data")
    elif qr_type == "file":
        uploaded_file = request.files["file_data"]
        if uploaded_file:
            file_id = fs.put(uploaded_file, filename=uploaded_file.filename)
            data = request.host_url + "download_file/" + str(file_id)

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
        "owner": session.get("username")
    })

    return render_template("download.html", file_id=str(qr_id))


@app.route("/get/<file_id>")
def get_qr(file_id):
    file_data = fs.get(ObjectId(file_id))
    return send_file(io.BytesIO(file_data.read()), mimetype="image/png")


@app.route("/download_file/<file_id>")
def download_file(file_id):
    file_data = fs.get(ObjectId(file_id))
    return send_file(io.BytesIO(file_data.read()), download_name=file_data.filename, as_attachment=True)


# ---------------- ADMIN ----------------
@app.route("/manager")
def manager():
    if "username" not in session:
        return redirect(url_for("index"))

    # No admin check, all logged-in users can access
    qrs = list(qr_collection.find())
    return render_template("manager.html", qrs=qrs)


@app.route("/delete/<qr_id>")
def delete_qr(qr_id):
    qr_collection.delete_one({"qr_id": ObjectId(qr_id)})    
    fs.delete(ObjectId(qr_id))
    return redirect(url_for("manager"))

@app.route("/update/<qr_id>", methods=["POST"])
def update_qr(qr_id):
    if "username" not in session:
        return redirect(url_for("index"))

    new_data = request.form.get("new_data")

    # Generate new QR image
    qr = qrcode.make(new_data)
    img_bytes = io.BytesIO()
    qr.save(img_bytes, format="PNG")
    img_bytes.seek(0)

    # Save new QR in GridFS
    new_qr_file_id = fs.put(img_bytes.getvalue(), filename="qr.png")

    # Update DB: replace both data + qr_id
    qr_collection.update_one(
        {"qr_id": ObjectId(qr_id)},
        {"$set": {"data": new_data, "qr_id": new_qr_file_id}}
    )

    # Delete old QR image file from GridFS
    fs.delete(ObjectId(qr_id))

    return redirect(url_for("manager"))

@app.route("/stats")
def stats():
    qr_type = request.args.get("type")  # capture ?type=url etc.

    if qr_type:
        # Get all QRs of that type
        filtered_qrs = list(qr_collection.find({"type": qr_type}))
        return render_template("stats.html", 
                               qr_type=qr_type, 
                               filtered_qrs=filtered_qrs, 
                               stats=None)

    # Default: Show counts grouped by type
    pipeline = [{"$group": {"_id": "$type", "count": {"$sum": 1}}}]
    stats = list(qr_collection.aggregate(pipeline))
    return render_template("stats.html", stats=stats)

@app.route("/history")
def history():
    qrs = qr_collection.find().sort("created_at", -1)
    return render_template("history.html", qrs=qrs)

# ---------------- RUN ----------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))  # Railway sets PORT automatically
    app.run(host="0.0.0.0", port=port, debug=True)