from flask import Blueprint, render_template, request, redirect, url_for, flash, make_response, session
from app.models import Customer, Product, Invoice, User
from bson import ObjectId
from io import BytesIO
from xhtml2pdf import pisa
import os
from datetime import datetime, timedelta
from functools import wraps


main_bp = Blueprint('main', __name__)

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'danger')
            return redirect(url_for('main.login'))
        return f(*args, **kwargs)
    return decorated_function

# --- Authentication Routes ---
@main_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        
        # Check if user already exists
        existing_user = User.get_by_email(email)
        if existing_user:
            flash('Email already registered. Please login.', 'danger')
            return redirect(url_for('main.login'))
        
        # Create new user with hashed password
        user_data = {
            "name": name,
            "email": email,
            "password": User.hash_password(password),
            "created_at": datetime.utcnow()
        }
        result = User.create(user_data)
        
        # Log the user in
        session['user_id'] = str(result.inserted_id)
        session['user_name'] = name
        session['user_email'] = email
        
        flash('Account created successfully! Welcome to InvoiceGen.', 'success')
        return redirect(url_for('main.index'))
    
    return render_template('signup.html')

@main_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        # Find user by email
        user = User.get_by_email(email)
        if not user:
            flash('Invalid email or password.', 'danger')
            return redirect(url_for('main.login'))
        
        # Verify password
        if not User.verify_password(user['password'], password):
            flash('Invalid email or password.', 'danger')
            return redirect(url_for('main.login'))
        
        # Log the user in
        session['user_id'] = str(user['_id'])
        session['user_name'] = user['name']
        session['user_email'] = user['email']
        
        flash(f'Welcome back, {user["name"]}!', 'success')
        return redirect(url_for('main.index'))
    
    return render_template('login.html')

@main_bp.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('main.login'))

@main_bp.route('/company-details', methods=['GET', 'POST'])
@login_required
def company_details():
    from flask import current_app
    user = User.get_by_id(session['user_id'])
    
    if request.method == 'POST':
        company_name = request.form.get('company_name')
        company_address = request.form.get('company_address')
        
        # Update user's company details
        current_app.db.users.update_one(
            {"_id": ObjectId(session['user_id'])},
            {"$set": {
                "company_name": company_name,
                "company_address": company_address
            }}
        )
        
        flash('Company details updated successfully!', 'success')
        return redirect(url_for('main.company_details'))
    
    return render_template('company_details.html', user=user)


@main_bp.route('/')
@login_required
def index():
    # Get stats only for the logged-in user
    from flask import current_app
    customers = list(current_app.db.customers.find({"user_id": session['user_id']}))
    products = list(current_app.db.products.find({"user_id": session['user_id']}))
    invoices = list(current_app.db.invoices.find({"user_id": session['user_id']}))
    
    customer_count = len(customers)
    invoice_count = len(invoices)
    total_revenue = sum(inv['total_amount'] for inv in invoices)
    
    return render_template('index.html', 
                           customer_count=customer_count,
                           invoice_count=invoice_count,
                           total_revenue=total_revenue)

# --- Customer Routes ---
@main_bp.route('/customers')
@login_required
def customers():
    # Get only customers for the logged-in user
    from flask import current_app
    all_customers = list(current_app.db.customers.find({"user_id": session['user_id']}))
    return render_template('customers.html', customers=all_customers)


@main_bp.route('/customers/add', methods=['GET', 'POST'])
@login_required
def add_customer():
    if request.method == 'POST':
        data = {
            "name": request.form.get('name'),
            "email": request.form.get('email'),
            "phone": request.form.get('phone'),
            "address": request.form.get('address'),
            "user_id": session['user_id']  # Add user_id
        }
        Customer.create(data)
        flash('Customer added successfully!', 'success')
        return redirect(url_for('main.customers'))
    return render_template('add_customer.html')

@main_bp.route('/customers/edit/<id>', methods=['GET', 'POST'])
@login_required
def edit_customer(id):
    customer = Customer.get_by_id(id)
    if request.method == 'POST':
        data = {
            "name": request.form.get('name'),
            "email": request.form.get('email'),
            "phone": request.form.get('phone'),
            "address": request.form.get('address')
        }
        Customer.update(id, data)
        flash('Customer updated successfully!', 'success')
        return redirect(url_for('main.customers'))
    return render_template('edit_customer.html', customer=customer)

@main_bp.route('/customers/delete/<id>')
@login_required
def delete_customer(id):
    Customer.delete(id)
    flash('Customer deleted successfully!', 'success')
    return redirect(url_for('main.customers'))

# --- Product Routes ---
@main_bp.route('/products')
@login_required
def products():
    # Get only products for the logged-in user
    from flask import current_app
    all_products = list(current_app.db.products.find({"user_id": session['user_id']}))
    return render_template('products.html', products=all_products)

@main_bp.route('/products/add', methods=['GET', 'POST'])
@login_required
def add_product():
    if request.method == 'POST':
        data = {
            "name": request.form.get('name'),
            "description": request.form.get('description'),
            "price": float(request.form.get('price')),
            "user_id": session['user_id']  # Add user_id
        }
        Product.create(data)
        flash('Product added successfully!', 'success')
        return redirect(url_for('main.products'))
    return render_template('add_product.html')

@main_bp.route('/products/edit/<id>', methods=['GET', 'POST'])
@login_required
def edit_product(id):
    product = Product.get_by_id(id)
    if request.method == 'POST':
        data = {
            "name": request.form.get('name'),
            "description": request.form.get('description'),
            "price": float(request.form.get('price'))
        }
        Product.update(id, data)
        flash('Product updated successfully!', 'success')
        return redirect(url_for('main.products'))
    return render_template('edit_product.html', product=product)

@main_bp.route('/products/delete/<id>')
@login_required
def delete_product(id):
    Product.delete(id)
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('main.products'))

# --- Invoice Routes ---
@main_bp.route('/invoices')
@login_required
def invoices():
    # Get only invoices for the logged-in user
    from flask import current_app
    all_invoices = list(current_app.db.invoices.find({"user_id": session['user_id']}).sort("created_at", -1))
    return render_template('invoices.html', invoices=all_invoices)

@main_bp.route('/invoices/create', methods=['GET', 'POST'])
@login_required
def create_invoice():
    if request.method == 'POST':
        customer_id = request.form.get('customer_id')
        customer = Customer.get_by_id(customer_id)
        
        items = []
        total_amount = 0
        
        product_ids = request.form.getlist('product_id[]')
        quantities = request.form.getlist('quantity[]')
        
        for pid, qty in zip(product_ids, quantities):
            if pid and qty:
                product = Product.get_by_id(pid)
                qty = int(qty)
                item_total = product['price'] * qty
                total_amount += item_total
                items.append({
                    "product_id": str(product['_id']),
                    "product_name": product['name'],
                    "price": product['price'],
                    "quantity": qty,
                    "total": item_total
                })
        
        invoice_data = {
            "customer_id": str(customer['_id']),
            "customer_name": customer['name'],
            "customer_address": customer.get('address', ''),
            "items": items,
            "total_amount": total_amount,
            "user_id": session['user_id'],  # Add user_id
            "created_at": datetime.utcnow()
        }
        
        Invoice.create(invoice_data)
        flash('Invoice created successfully!', 'success')
        return redirect(url_for('main.invoices'))
        
    # Get only user's own customers and products
    from flask import current_app
    customers = list(current_app.db.customers.find({"user_id": session['user_id']}))
    products = list(current_app.db.products.find({"user_id": session['user_id']}))
    return render_template('create_invoice.html', customers=customers, products=products)

from xhtml2pdf import pisa
from io import BytesIO
from flask import make_response, current_app
import os

def link_callback(uri, rel):
    """
    Convert HTML URIs to absolute system paths so xhtml2pdf can access those resources
    """
    # Get absolute path to static directory
    static_root = os.path.join(current_app.root_path, 'static')
    
    # Convert /static/ path to absolute system path
    if uri.startswith('/static/'):
        path = os.path.join(static_root, uri.replace('/static/', ''))
    elif uri.startswith('static/'):
        path = os.path.join(static_root, uri.replace('static/', ''))
    else:
        return uri

    # Make sure file exists
    if not os.path.isfile(path):
        print(f"PDF Asset not found: {path}")
        return uri
        
    return path

def number_to_words(n):
    """Convert a number to words (Indian numbering system)"""
    try:
        n = int(n)
        if n == 0:
            return "Zero"
        
        ones = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"]
        teens = ["Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"]
        tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]
        
        def convert_below_thousand(num):
            if num == 0:
                return ""
            elif num < 10:
                return ones[num]
            elif num < 20:
                return teens[num - 10]
            elif num < 100:
                return tens[num // 10] + (" " + ones[num % 10] if num % 10 != 0 else "")
            else:
                return ones[num // 100] + " Hundred" + (" " + convert_below_thousand(num % 100) if num % 100 != 0 else "")
        
        if n < 1000:
            return convert_below_thousand(n)
        elif n < 100000:
            thousands = n // 1000
            remainder = n % 1000
            result = convert_below_thousand(thousands) + " Thousand"
            if remainder > 0:
                result += " " + convert_below_thousand(remainder)
            return result
        elif n < 10000000:
            lakhs = n // 100000
            remainder = n % 100000
            result = convert_below_thousand(lakhs) + " Lakh"
            if remainder >= 1000:
                result += " " + convert_below_thousand(remainder // 1000) + " Thousand"
                if remainder % 1000 > 0:
                    result += " " + convert_below_thousand(remainder % 1000)
            elif remainder > 0:
                result += " " + convert_below_thousand(remainder)
            return result
        else:
            crores = n // 10000000
            remainder = n % 10000000
            result = convert_below_thousand(crores) + " Crore"
            if remainder >= 100000:
                result += " " + convert_below_thousand(remainder // 100000) + " Lakh"
                remainder = remainder % 100000
            if remainder >= 1000:
                result += " " + convert_below_thousand(remainder // 1000) + " Thousand"
                remainder = remainder % 1000
            if remainder > 0:
                result += " " + convert_below_thousand(remainder)
            return result
    except:
        return "Zero"

@main_bp.route('/invoices/pdf/<id>')
def invoice_pdf(id):
    invoice = Invoice.get_by_id(id)
    
    # Calculate total with tax
    total_with_tax = invoice['total_amount'] * 1.18
    amount_in_words = number_to_words(int(total_with_tax))
    
    # Get user's company details
    user = User.get_by_id(session['user_id'])
    company_name = user.get('company_name', 'InvoiceGen')
    company_address = user.get('company_address', '#45 Residency Road, Bangalore - 560025, Karnataka, India')

    # Render the HTML template for the PDF
    html = render_template('invoice_pdf.html', 
                         invoice=invoice, 
                         amount_in_words=amount_in_words, 
                         timedelta=timedelta,
                         company_name=company_name,
                         company_address=company_address)
    
    # Create PDF
    result = BytesIO()
    pdf = pisa.pisaDocument(
        BytesIO(html.encode("UTF-8")), 
        result, 
        encoding='UTF-8',
        link_callback=link_callback
    )
    
    if not pdf.err:
        response = make_response(result.getvalue())
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'inline; filename=invoice_{id}.pdf'
        return response
    
    return "Error generating PDF"
