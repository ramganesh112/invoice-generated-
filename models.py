from flask import current_app
from bson import ObjectId
from datetime import datetime

class Customer:
    def __init__(self, name, email, phone, address):
        self.name = name
        self.email = email
        self.phone = phone
        self.address = address
        self.created_at = datetime.utcnow()

    def to_dict(self):
        return {
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "address": self.address,
            "created_at": self.created_at
        }

    @staticmethod
    def create(data):
        return current_app.db.customers.insert_one(data)

    @staticmethod
    def get_all():
        return list(current_app.db.customers.find())

    @staticmethod
    def get_by_id(customer_id):
        return current_app.db.customers.find_one({"_id": ObjectId(customer_id)})

    @staticmethod
    def update(customer_id, data):
        return current_app.db.customers.update_one(
            {"_id": ObjectId(customer_id)},
            {"$set": data}
        )

    @staticmethod
    def delete(customer_id):
        return current_app.db.customers.delete_one({"_id": ObjectId(customer_id)})

class Product:
    def __init__(self, name, description, price):
        self.name = name
        self.description = description
        self.price = float(price)
        self.created_at = datetime.utcnow()

    def to_dict(self):
        return {
            "name": self.name,
            "description": self.description,
            "price": self.price,
            "created_at": self.created_at
        }

    @staticmethod
    def create(data):
        return current_app.db.products.insert_one(data)

    @staticmethod
    def get_all():
        return list(current_app.db.products.find())

    @staticmethod
    def get_by_id(product_id):
        return current_app.db.products.find_one({"_id": ObjectId(product_id)})

    @staticmethod
    def update(product_id, data):
        return current_app.db.products.update_one(
            {"_id": ObjectId(product_id)},
            {"$set": data}
        )

    @staticmethod
    def delete(product_id):
        return current_app.db.products.delete_one({"_id": ObjectId(product_id)})

class Invoice:
    def __init__(self, customer_id, customer_name, items, total_amount):
        self.customer_id = customer_id
        self.customer_name = customer_name
        self.items = items  # List of dicts: {product_id, product_name, quantity, price, total}
        self.total_amount = total_amount
        self.created_at = datetime.utcnow()

    def to_dict(self):
        return {
            "customer_id": self.customer_id,
            "customer_name": self.customer_name,
            "items": self.items,
            "total_amount": self.total_amount,
            "created_at": self.created_at
        }

    @staticmethod
    def create(data):
        return current_app.db.invoices.insert_one(data)

    @staticmethod
    def get_all():
        return list(current_app.db.invoices.find().sort("created_at", -1))


    @staticmethod
    def get_by_id(invoice_id):
        return current_app.db.invoices.find_one({"_id": ObjectId(invoice_id)})

class User:
    def __init__(self, name, email, password=None):
        self.name = name
        self.email = email
        self.password = password
        self.created_at = datetime.utcnow()

    def to_dict(self):
        return {
            "name": self.name,
            "email": self.email,
            "password": self.password,
            "created_at": self.created_at
        }

    @staticmethod
    def hash_password(password):
        from werkzeug.security import generate_password_hash
        return generate_password_hash(password)
    
    @staticmethod
    def verify_password(stored_password, provided_password):
        from werkzeug.security import check_password_hash
        return check_password_hash(stored_password, provided_password)

    @staticmethod
    def create(data):
        return current_app.db.users.insert_one(data)

    @staticmethod
    def get_all():
        return list(current_app.db.users.find())

    @staticmethod
    def get_by_email(email):
        return current_app.db.users.find_one({"email": email})

    @staticmethod
    def get_by_id(user_id):
        return current_app.db.users.find_one({"_id": ObjectId(user_id)})

