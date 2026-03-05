from flask import Flask
from pymongo import MongoClient
import os

def create_app():
    app = Flask(__name__)
    
    # Configuration
    # In a real app, use environment variables. 
    # Using the provided link directly for now as requested, but normally we'd hide the password.
    app.config['MONGO_URI'] = "mongodb+srv://Mainproject:24072003@cluster0.mnv3jv2.mongodb.net/?appName=Cluster0"
    app.secret_key = 'dev_key_secret' # Change this for production

    # Database initialization
    try:
        client = MongoClient(app.config['MONGO_URI'])
        app.db = client.get_database("InvoiceGeneratorDB") # Default DB name
        # Test connection
        client.admin.command('ping')
        print("Connected to MongoDB successfully!")
    except Exception as e:
        print(f"Error connecting to MongoDB: {e}")

    # Register Blueprints (will add later)
    from .routes import main_bp
    app.register_blueprint(main_bp)

    return app
