# ---------------- USER HISTORY ----------------
@app.route("/history")
def history():
    if "username" not in session:
        flash("Please login first")
        return redirect(url_for("index"))

    user_qrs = list(qr_collection.find({"owner": session["username"]}))
    return render_template("history.html", qrs=user_qrs)


# ---------------- ADMIN ----------------
@app.route("/manager")
def manager():
    if "username" not in session:
        return redirect(url_for("index"))

    user = users_collection.find_one({"username": session["username"]})
    if not user or user.get("role") != "admin":
        flash("Admins only!")
        return redirect(url_for("index"))

    qrs = list(qr_collection.find())
    return render_template("manager.html", qrs=qrs)


@app.route("/delete/<qr_id>")
def delete_qr(qr_id):
    qr_doc = qr_collection.find_one({"qr_id": ObjectId(qr_id)})
    if qr_doc:
        # Delete QR image from GridFS
        fs.delete(ObjectId(qr_doc["qr_id"]))
        # Delete file if it exists
        if qr_doc.get("file_id"):
            fs.delete(ObjectId(qr_doc["file_id"]))
        # Delete record
        qr_collection.delete_one({"qr_id": ObjectId(qr_id)})
        flash("QR deleted successfully")
    else:
        flash("QR not found")
    return redirect(url_for("manager"))


@app.route("/stats")
def stats():
    pipeline = [
        {"$group": {"_id": "$type", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    stats = list(qr_collection.aggregate(pipeline))
    return render_template("stats.html", stats=stats)
