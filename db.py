# from pymongo import MongoClient
# import gridfs

# client = MongoClient("mongodb://localhost:27017/")
# db = client["qr_app"]   # one consistent DB
# fs = gridfs.GridFS(db)

# qr_collection = db["qr_data"]
# users_collection = db["users"]

# # Index for faster login lookups
# users_collection.create_index("username", unique=True)
import os
from pymongo import MongoClient
import gridfs
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Get the Mongo URI from .env
mongo_uri = os.getenv("MONGO_URI")

# Connect to MongoDB Atlas
client = MongoClient(mongo_uri)

# Use qr_app database (already included in URI)
db = client.get_database()

# GridFS setup
fs = gridfs.GridFS(db)

# Collections
qr_collection = db["qr_data"]
users_collection = db["users"]

# Index for faster login lookups
users_collection.create_index("username", unique=True)
