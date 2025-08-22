from pymongo import MongoClient
import gridfs

client = MongoClient("mongodb://localhost:27017/")
db = client["qr_app"]   # one consistent DB
fs = gridfs.GridFS(db)

qr_collection = db["qr_data"]
users_collection = db["users"]

# Index for faster login lookups
users_collection.create_index("username", unique=True)
