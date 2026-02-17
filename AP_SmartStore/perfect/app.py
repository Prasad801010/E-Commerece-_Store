from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3
import os
from werkzeug.utils import secure_filename
from datetime import datetime
import random
import pyotp
import qrcode
from io import BytesIO
import base64
from PIL import Image
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

app = Flask(__name__)
app.secret_key = 'your-secret-key'

# Create static/images directory if it doesn't exist
UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'images')
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# OTP settings
OTP_EXPIRY = 300  # seconds

# Email settings
EMAIL_SENDER = "shitolegrowers09@gmail.com"
EMAIL_PASSWORD = "fcpq cjnb salr ovpl"
EMAIL_SMTP_SERVER = "smtp.gmail.com"
EMAIL_SMTP_PORT = 587

# UPI payment QR details
UPI_ID = "8669611056@ptyes"
UPI_MERCHANT_NAME = "Abhi Prasad Store"

# Initialize OTP dictionary to store OTPs temporarily
otp_store = {}

# Image settings
PRODUCT_IMAGE_SIZE = (300, 300)  # Standard size for product images (width, height)
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def resize_and_save_image(file, filename):
    """Resize the image to a standard size and save it"""
    img_path = os.path.join(UPLOAD_FOLDER, filename)
    
    # Open and resize the image
    with Image.open(file) as img:
        # Resize to fixed size while maintaining aspect ratio
        img.thumbnail(PRODUCT_IMAGE_SIZE, Image.Resampling.LANCZOS)
        
        # Create a new image with exact dimensions and white background
        new_img = Image.new("RGB", PRODUCT_IMAGE_SIZE, "white")
        
        # Calculate position to paste the resized image (center it)
        paste_x = (PRODUCT_IMAGE_SIZE[0] - img.width) // 2
        paste_y = (PRODUCT_IMAGE_SIZE[1] - img.height) // 2
        
        # Paste the resized image onto the background
        new_img.paste(img, (paste_x, paste_y))
        
        # Save the finalized image
        new_img.save(img_path)
    
    return filename

def send_email_otp(email, otp):
    """Send OTP via email using SMTP"""
    try:
        # Create the email subject and body
        subject = f"Your OTP for AP Smart Store: {otp}"
        body = f"""
        Your OTP is: {otp}
        
        It will expire in 5 minutes.
        
        Please do not share this code with anyone.
        
        Thanks,
        AP Smart Store
        """

        # Setup the MIME
        message = MIMEMultipart()
        message["From"] = EMAIL_SENDER
        message["To"] = email
        message["Subject"] = subject

        # Attach the body of the email to the message instance
        message.attach(MIMEText(body, "plain"))

        # For debugging - print the email content
        print(f"Attempting to send email to: {email}")

        # Setup the SMTP server and send the email
        try:
            server = smtplib.SMTP(EMAIL_SMTP_SERVER, EMAIL_SMTP_PORT)
            server.starttls()  # Upgrade to a secure connection
            
            # Login to the email account
            print("Attempting to login to Gmail...")
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            
            # Send the email
            print(f"Sending email to {email}...")
            server.sendmail(EMAIL_SENDER, email, message.as_string())
            
            print(f"Email OTP sent successfully to {email}")
            server.quit()
            return {
                'success': True,
                'message': 'OTP sent successfully via email'
            }
        except Exception as e:
            print(f"SMTP Error: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'message': f'Failed to send email: {str(e)}'
            }
            
    except Exception as e:
        print(f"Error sending email OTP: {str(e)}")
        return {
            'success': False,
            'error': str(e),
            'message': 'Failed to send OTP via email. Please check your email address.'
        }

def init_db():
    conn = sqlite3.connect('grocery.db')
    c = conn.cursor()
    
    # Create admin table
    c.execute('''
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    
    # Insert default admin if not exists
    c.execute('INSERT OR IGNORE INTO admin (username, password) VALUES (?, ?)', 
             ('admin', 'admin123'))
    
    # Create users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fullname TEXT NOT NULL,
            mobile TEXT UNIQUE NOT NULL,
            email TEXT
        )
    ''')
    
    # Add email column to users table if it doesn't exist
    try:
        c.execute('ALTER TABLE users ADD COLUMN email TEXT')
    except sqlite3.OperationalError:
        # Column already exists, ignore the error
        pass
    
    # Create products table
    c.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            category TEXT NOT NULL,
            image TEXT,
            stock INTEGER NOT NULL
        )
    ''')
    
    # Add barcode column to products table if it doesn't exist
    try:
        c.execute('ALTER TABLE products ADD COLUMN barcode TEXT')
    except sqlite3.OperationalError:
        # Column already exists, ignore the error
        pass
    
    # Create cart table
    c.execute('''
        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    # Create orders table
    c.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            order_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            delivery_charge REAL NOT NULL DEFAULT 50.0,
            total_amount REAL NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Create sales table
    c.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            price_per_unit REAL NOT NULL,
            total_price REAL NOT NULL,
            sale_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (order_id) REFERENCES orders (id),
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    conn.commit()
    conn.close()

@app.route('/')
def index():
    if 'user' in session:
        return redirect(url_for('home'))
    return render_template('login.html')

@app.route('/send-otp', methods=['POST'])
def send_otp():
    data = request.get_json()
    mobile = data.get('mobile')
    email = data.get('email')
    
    if not mobile:
        return jsonify({'success': False, 'message': 'Mobile number is required'})
    
    if not email:
        return jsonify({'success': False, 'message': 'Email address is required'})
    
    # Validate mobile number is 10 digits
    if not mobile.isdigit() or len(mobile) != 10:
        return jsonify({'success': False, 'message': 'Please enter a valid 10-digit mobile number'})
    
    # Generate a random 6-digit OTP
    otp_secret = pyotp.random_base32()
    totp = pyotp.TOTP(otp_secret, interval=OTP_EXPIRY)
    otp = totp.now()
    
    # Store OTP data with the mobile number as key
    otp_store[mobile] = {
        'otp_secret': otp_secret,
        'timestamp': datetime.now(),
        'email': email
    }
    
    # Try to send OTP via email
    email_result = send_email_otp(email, otp)
    
    # Always return the OTP for manual entry (for testing & as fallback)
    response = {
        'success': True, 
        'message': email_result.get('message', 'OTP generated successfully'),
        'email_sent': email_result.get('success', False),
        'email': email
    }
    
    # If there was an error with email sending, include error details
    if not email_result.get('success', False) and 'error' in email_result:
        response['error_details'] = email_result.get('error')
    
    return jsonify(response)

@app.route('/verify-otp', methods=['POST'])
def verify_otp():
    data = request.get_json()
    mobile = data.get('mobile')
    fullname = data.get('fullname')
    email = data.get('email')
    user_otp = data.get('otp')
    
    if not mobile or not user_otp:
        return jsonify({'success': False, 'message': 'Mobile number and OTP are required'})
    
    # Validate mobile number is 10 digits
    if not mobile.isdigit() or len(mobile) != 10:
        return jsonify({'success': False, 'message': 'Please enter a valid 10-digit mobile number'})
    
    # Check if OTP was generated for this number
    if mobile not in otp_store:
        return jsonify({'success': False, 'message': 'Please request a new OTP'})
    
    # Verify OTP
    otp_data = otp_store[mobile]
    totp = pyotp.TOTP(otp_data['otp_secret'], interval=OTP_EXPIRY)
    
    if totp.verify(user_otp):
        # OTP is valid, clean up and proceed with login
        stored_email = otp_data.get('email', '')
        del otp_store[mobile]
        
        conn = sqlite3.connect('grocery.db')
        c = conn.cursor()
        
        # Check if user exists
        c.execute('SELECT * FROM users WHERE mobile = ?', (mobile,))
        existing_user = c.fetchone()
        
        if existing_user:
            # Update existing user with email if provided
            if email and email != existing_user[3]:  # Check if email is different
                c.execute('UPDATE users SET fullname = ?, email = ? WHERE mobile = ?', 
                        (fullname, email, mobile))
        else:
            # Insert new user with email
            c.execute('INSERT INTO users (fullname, mobile, email) VALUES (?, ?, ?)', 
                    (fullname, mobile, email))
        
        conn.commit()
        
        # Get updated user data
        c.execute('SELECT * FROM users WHERE mobile = ?', (mobile,))
        user = c.fetchone()
        
        conn.close()
        
        if user:
            session['user'] = {
                'id': user[0], 
                'fullname': user[1], 
                'mobile': user[2],
                'email': user[3] if len(user) > 3 else ''
            }
            return jsonify({'success': True})
        
        return jsonify({'success': False, 'message': 'Login failed'})
    else:
        return jsonify({'success': False, 'message': 'Invalid OTP'})

@app.route('/login', methods=['POST'])
def login():
    # This route is kept for backward compatibility
    # But now it just initiates the OTP process
    data = request.get_json()
    fullname = data.get('fullname')
    mobile = data.get('mobile')
    email = data.get('email')
    
    if not mobile:
        return jsonify({'success': False, 'message': 'Mobile number is required'})
    
    if not email:
        return jsonify({'success': False, 'message': 'Email address is required'})
    
    # Validate mobile number is 10 digits
    if not mobile.isdigit() or len(mobile) != 10:
        return jsonify({'success': False, 'message': 'Please enter a valid 10-digit mobile number'})
    
    # For the upgrade, redirect to OTP flow
    return jsonify({
        'success': True,
        'require_otp': True,
        'message': 'Please verify your email'
    })

@app.route('/home')
def home():
    if 'user' not in session:
        return redirect(url_for('index'))
    
    conn = sqlite3.connect('grocery.db')
    c = conn.cursor()
    
    try:
        # Get products
        c.execute('SELECT * FROM products')
        products = c.fetchall()
        
        # Get cart count
        c.execute('SELECT SUM(quantity) FROM cart WHERE user_id = ?', (session['user']['id'],))
        cart_count = c.fetchone()[0] or 0
        
        return render_template('home.html', 
                            user=session['user'],
                            products=products,
                            cart_count=cart_count)
    finally:
        conn.close()

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('index'))

@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    if 'user' not in session:
        return jsonify({'success': False, 'message': 'Please login first'})
        
    data = request.get_json()
    product_id = data.get('product_id')
    quantity = data.get('quantity', 1)
    
    if not product_id:
        return jsonify({'success': False, 'message': 'Product ID is required'})
    
    conn = sqlite3.connect('grocery.db')
    c = conn.cursor()
    
    try:
        # Check if product exists and has enough stock
        c.execute('SELECT stock FROM products WHERE id = ?', (product_id,))
        result = c.fetchone()
        if not result:
            return jsonify({'success': False, 'message': 'Product not found'})
        
        available_stock = result[0]
        if available_stock < quantity:
            return jsonify({'success': False, 'message': 'Not enough stock available'})
        
        # Check if product already in cart
        c.execute('SELECT quantity FROM cart WHERE user_id = ? AND product_id = ?', 
                 (session['user']['id'], product_id))
        existing_item = c.fetchone()
        
        if existing_item:
            # Update quantity if already in cart
            new_quantity = existing_item[0] + quantity
            if new_quantity > available_stock:
                return jsonify({'success': False, 'message': 'Not enough stock available'})
                
            c.execute('''
                UPDATE cart 
                SET quantity = ? 
                WHERE user_id = ? AND product_id = ?
            ''', (new_quantity, session['user']['id'], product_id))
        else:
            # Add new item to cart
            c.execute('''
                INSERT INTO cart (user_id, product_id, quantity)
                VALUES (?, ?, ?)
            ''', (session['user']['id'], product_id, quantity))
        
        conn.commit()
        
        # Get updated cart count
        c.execute('SELECT SUM(quantity) FROM cart WHERE user_id = ?', (session['user']['id'],))
        cart_count = c.fetchone()[0] or 0
        
        return jsonify({
            'success': True, 
            'message': 'Product added to cart',
            'cart_count': cart_count
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})
    finally:
        conn.close()

@app.route('/cart')
def view_cart():
    if 'user' not in session:
        return redirect(url_for('index'))
    
    conn = sqlite3.connect('grocery.db')
    c = conn.cursor()
    
    try:
        # Get cart items with product details
        c.execute('''
            SELECT p.id, p.name, p.price, p.image, c.quantity
            FROM cart c
            JOIN products p ON c.product_id = p.id
            WHERE c.user_id = ?
        ''', (session['user']['id'],))
        
        cart_items = c.fetchall()
        
        # Calculate total
        total = sum(item[2] * item[4] for item in cart_items)
        
        # Return JSON if requested via AJAX
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            cart_data = [{
                'id': item[0],
                'name': item[1],
                'price': float(item[2]),  # Convert Decimal to float for JSON
                'image': item[3],
                'quantity': item[4]
            } for item in cart_items]
            
            return jsonify({
                'cart': cart_data,
                'total': float(total)  # Convert Decimal to float for JSON
            })
        
        # Otherwise render template
        return render_template('cart.html', 
                            user=session['user'],
                            cart=cart_items,
                            total=total)
                            
    except Exception as e:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'error': str(e)}), 500
        raise e
    finally:
        conn.close()

@app.route('/update_cart', methods=['POST'])
def update_cart():
    if 'user' not in session:
        return jsonify({'success': False, 'message': 'Please login first'})
    
    data = request.get_json()
    product_id = data.get('product_id')
    quantity = data.get('quantity', 0)
    
    conn = sqlite3.connect('grocery.db')
    c = conn.cursor()
    
    try:
        if quantity > 0:
            # Check stock availability
            available_stock = c.execute('SELECT stock FROM products WHERE id = ?', (product_id,)).fetchone()[0]
            if quantity > available_stock:
                return jsonify({'success': False, 'message': 'Not enough stock available'})
            
            # Update quantity
            c.execute('''
                UPDATE cart 
                SET quantity = ? 
                WHERE user_id = ? AND product_id = ?
            ''', (quantity, session['user']['id'], product_id))
        else:
            # Remove item from cart
            c.execute('''
                DELETE FROM cart 
                WHERE user_id = ? AND product_id = ?
            ''', (session['user']['id'], product_id))
        
        conn.commit()
        
        # Get updated cart total
        c.execute('''
            SELECT SUM(p.price * c.quantity)
            FROM cart c
            JOIN products p ON c.product_id = p.id
            WHERE c.user_id = ?
        ''', (session['user']['id'],))
        total = c.fetchone()[0] or 0
        
        # Get updated cart count
        c.execute('SELECT SUM(quantity) FROM cart WHERE user_id = ?', (session['user']['id'],))
        cart_count = c.fetchone()[0] or 0
        
        return jsonify({
            'success': True,
            'total': total,
            'cart_count': cart_count
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})
    finally:
        conn.close()

# Admin routes
@app.route('/admin')
def admin_login():
    if 'admin' in session:
        return redirect(url_for('admin_dashboard'))
    return render_template('admin_login.html')

@app.route('/admin/login', methods=['POST'])
def admin_login_post():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    conn = sqlite3.connect('grocery.db')
    c = conn.cursor()
    
    c.execute('SELECT * FROM admin WHERE username = ? AND password = ?', 
             (username, password))
    admin = c.fetchone()
    
    conn.close()
    
    if admin:
        session['admin'] = {'id': admin[0], 'username': admin[1]}
        return jsonify({'success': True})
    
    return jsonify({'success': False, 'message': 'Invalid credentials'})

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect(url_for('admin_login'))
    
    conn = sqlite3.connect('grocery.db')
    c = conn.cursor()
    
    c.execute('SELECT * FROM products')
    products = c.fetchall()
    
    conn.close()
    
    return render_template('admin_dashboard.html', 
                         admin=session['admin'],
                         products=products)

@app.route('/admin/product/add', methods=['POST'])
def add_product():
    if 'admin' not in session:
        return jsonify({'success': False, 'message': 'Not authorized'})
    
    try:
        # Get form data
        product_id = request.form.get('id')
        name = request.form.get('name')
        price = request.form.get('price')
        category = request.form.get('category')
        stock = request.form.get('stock')
        barcode = request.form.get('barcode')
        
        # Handle image file
        if 'image' not in request.files:
            return jsonify({'success': False, 'message': 'No image file provided'})
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({'success': False, 'message': 'No selected file'})
        
        if file and allowed_file(file.filename):
            # Secure the filename
            filename = secure_filename(file.filename)
            # Resize and save the image
            filename = resize_and_save_image(file, filename)
        else:
            filename = 'default-product.jpg'
        
        conn = sqlite3.connect('grocery.db')
        c = conn.cursor()
        
        # Check if ID already exists
        c.execute('SELECT id FROM products WHERE id = ?', (product_id,))
        if c.fetchone():
            return jsonify({
                'success': False,
                'message': f'Product with ID {product_id} already exists'
            })
        
        # Check if barcode already exists
        if barcode:
            c.execute('SELECT id FROM products WHERE barcode = ?', (barcode,))
            if c.fetchone():
                return jsonify({
                    'success': False,
                    'message': f'Product with barcode {barcode} already exists'
                })
            
        c.execute('''
            INSERT INTO products (id, name, price, category, image, stock, barcode)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (product_id, name, price, category, filename, stock, barcode))
        
        conn.commit()
        
        return jsonify({
            'success': True,
            'message': 'Product added successfully',
            'product_id': product_id
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})
    finally:
        if 'conn' in locals():
            conn.close()

@app.route('/admin/product/edit', methods=['POST'])
def edit_product():
    if 'admin' not in session:
        return jsonify({'success': False, 'message': 'Not authorized'})
    
    try:
        # Get form data
        product_id = request.form.get('id')
        name = request.form.get('name')
        price = request.form.get('price')
        category = request.form.get('category')
        stock = request.form.get('stock')
        barcode = request.form.get('barcode')
        
        if not all([product_id, name, price, category, stock]):
            return jsonify({'success': False, 'message': 'All fields except image and barcode are required'})
        
        conn = sqlite3.connect('grocery.db')
        c = conn.cursor()
        
        try:
            # Check if barcode already exists for a different product
            if barcode:
                c.execute('SELECT id FROM products WHERE barcode = ? AND id != ?', (barcode, product_id))
                if c.fetchone():
                    return jsonify({
                        'success': False,
                        'message': f'Product with barcode {barcode} already exists'
                    })

            # Handle image file if provided
            if 'image' in request.files and request.files['image'].filename != '':
                file = request.files['image']
                if file and allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    # Resize and save the image
                    filename = resize_and_save_image(file, filename)
                    
                    # Update product with new image
                    c.execute('''
                        UPDATE products 
                        SET name = ?, price = ?, category = ?, image = ?, stock = ?, barcode = ?
                        WHERE id = ?
                    ''', (name, price, category, filename, stock, barcode, product_id))
                else:
                    return jsonify({'success': False, 'message': 'Invalid file type'})
            else:
                # Update product without changing image
                c.execute('''
                    UPDATE products 
                    SET name = ?, price = ?, category = ?, stock = ?, barcode = ?
                    WHERE id = ?
                ''', (name, price, category, stock, barcode, product_id))
            
            conn.commit()
            
            return jsonify({
                'success': True,
                'message': 'Product updated successfully'
            })
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)})
        finally:
            conn.close()
            
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/admin/product/delete', methods=['POST'])
def delete_product():
    if 'admin' not in session:
        return jsonify({'success': False, 'message': 'Not authorized'})
    
    data = request.get_json()
    product_id = data.get('id')
    
    conn = sqlite3.connect('grocery.db')
    c = conn.cursor()
    
    try:
        # Delete product
        c.execute('DELETE FROM products WHERE id = ?', (product_id,))
        
        # Delete from all carts
        c.execute('DELETE FROM cart WHERE product_id = ?', (product_id,))
        
        conn.commit()
        
        return jsonify({
            'success': True,
            'message': 'Product deleted successfully'
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})
    finally:
        conn.close()

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    return redirect(url_for('admin_login'))

@app.route('/checkout', methods=['POST'])
def checkout():
    if 'user' not in session:
        return jsonify({'success': False, 'message': 'Please login first'})

    conn = sqlite3.connect('grocery.db')
    c = conn.cursor()
    
    try:
        # Get cart items from database
        c.execute('''
            SELECT p.name, c.quantity, p.price, (p.price * c.quantity) as total, p.id, p.stock
            FROM cart c
            JOIN products p ON c.product_id = p.id
            WHERE c.user_id = ?
        ''', (session['user']['id'],))
        
        cart_items = c.fetchall()
        
        if not cart_items:
            return jsonify({'success': False, 'message': 'Your cart is empty'})

        # Calculate totals
        subtotal = sum(item[3] for item in cart_items)
        delivery_charge = 50
        total = subtotal + delivery_charge

        # Generate bill number
        bill_number = f"BILL-{random.randint(1000, 9999)}-{datetime.now().strftime('%Y%m%d')}"
        
        # Generate payment QR code
        payment_data = f"upi://pay?pa={UPI_ID}&pn={UPI_MERCHANT_NAME}&am={total}&cu=INR&tn=Order {bill_number}"
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(payment_data)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buffered = BytesIO()
        img.save(buffered)
        payment_qr_code = base64.b64encode(buffered.getvalue()).decode()

        # Store payment info and cart in session for confirmation after payment
        session['payment_data'] = {
            'bill_number': bill_number,
            'cart_items': cart_items,
            'subtotal': subtotal,
            'delivery_charge': delivery_charge,
            'total': total,
            'payment_qr_code': payment_qr_code,
            'upi_id': UPI_ID
        }
        
        # Return success response with payment info
        return jsonify({
            'success': True,
            'payment_required': True,
            'payment_data': {
                'qr_code': payment_qr_code,
                'upi_id': UPI_ID,
                'amount': total,
                'merchant_name': UPI_MERCHANT_NAME
            }
        })
                             
    except Exception as e:
        print("Error in checkout:", str(e))  # Debug print
        conn.rollback()
        return jsonify({'success': False, 'message': str(e)})
    finally:
        conn.close()

@app.route('/confirm-payment', methods=['POST'])
def confirm_payment():
    if 'user' not in session or 'payment_data' not in session:
        return jsonify({'success': False, 'message': 'Invalid session state'})
    
    payment_data = session['payment_data']
    
    conn = sqlite3.connect('grocery.db')
    c = conn.cursor()
    
    try:
        # Create order record
        c.execute('''
            INSERT INTO orders (user_id, delivery_charge, total_amount)
            VALUES (?, ?, ?)
        ''', (session['user']['id'], payment_data['delivery_charge'], payment_data['total']))
        
        order_id = c.lastrowid

        # Record sales for each item
        for item in payment_data['cart_items']:
            name, quantity, price, item_total, product_id, current_stock = item
            
            # Update product stock
            new_stock = current_stock - quantity
            if new_stock < 0:
                conn.rollback()
                return jsonify({'success': False, 'message': f'Not enough stock for {name}'})
            
            c.execute('UPDATE products SET stock = ? WHERE id = ?', (new_stock, product_id))
            
            # Record sale
            c.execute('''
                INSERT INTO sales (order_id, user_id, product_id, quantity, price_per_unit, total_price)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (order_id, session['user']['id'], product_id, quantity, price, item_total))

        # Clear user's cart
        c.execute('DELETE FROM cart WHERE user_id = ?', (session['user']['id'],))
        
        # Commit all database changes
        conn.commit()

        # Store bill data in session
        session['bill_data'] = {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'time': datetime.now().strftime('%H:%M:%S'),
            'bill_number': payment_data['bill_number'],
            'items': [
                {
                    'name': item[0],
                    'quantity': item[1],
                    'price': float(item[2]),
                    'total': float(item[3])
                }
                for item in payment_data['cart_items']
            ],
            'subtotal': float(payment_data['subtotal']),
            'delivery_charge': float(payment_data['delivery_charge']),
            'total': float(payment_data['total'])
        }
        
        # Clean up session payment data
        session.pop('payment_data', None)
        
        # Return success response with redirect URL
        return jsonify({
            'success': True,
            'redirect_url': url_for('bill')
        })
                             
    except Exception as e:
        print("Error in confirm-payment:", str(e))
        conn.rollback()
        return jsonify({'success': False, 'message': str(e)})
    finally:
        conn.close()

@app.route('/bill')
def bill():
    if 'bill_data' not in session:
        print("No bill data found in session")  # Debug print
        return redirect(url_for('home'))
        
    # Get bill data from session
    bill_data = session['bill_data']
    print("Rendering bill with data:", bill_data)  # Debug print
    
    # Don't clear bill data immediately to allow for refresh
    # session.pop('bill_data', None)
    
    return render_template('bill.html',
                         date=bill_data['date'],
                         time=bill_data['time'],
                         bill_number=bill_data['bill_number'],
                         items=bill_data['items'],
                         subtotal=bill_data['subtotal'],
                         delivery_charge=bill_data['delivery_charge'],
                         total=bill_data['total'])

@app.route('/admin/sales')
def admin_sales():
    if 'admin' not in session:
        return redirect(url_for('admin_login'))
    
    report_type = request.args.get('type', 'daily')  # daily, monthly, or custom
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    conn = sqlite3.connect('grocery.db')
    c = conn.cursor()
    
    try:
        if report_type == 'daily':
            c.execute('''
                SELECT 
                    p.name,
                    p.category,
                    SUM(s.quantity) as total_quantity,
                    SUM(s.total_price) as total_sales,
                    strftime('%Y-%m-%d', s.sale_date) as sale_date
                FROM sales s
                JOIN products p ON s.product_id = p.id
                WHERE DATE(s.sale_date) = DATE('now')
                GROUP BY p.id, strftime('%Y-%m-%d', s.sale_date)
                ORDER BY total_sales DESC
            ''')
        elif report_type == 'monthly':
            c.execute('''
                SELECT 
                    p.name,
                    p.category,
                    SUM(s.quantity) as total_quantity,
                    SUM(s.total_price) as total_sales,
                    strftime('%Y-%m', s.sale_date) as sale_month
                FROM sales s
                JOIN products p ON s.product_id = p.id
                WHERE strftime('%Y-%m', s.sale_date) = strftime('%Y-%m', 'now')
                GROUP BY p.id, strftime('%Y-%m', s.sale_date)
                ORDER BY total_sales DESC
            ''')
        else:  # custom date range
            c.execute('''
                SELECT 
                    p.name,
                    p.category,
                    SUM(s.quantity) as total_quantity,
                    SUM(s.total_price) as total_sales,
                    strftime('%Y-%m-%d', s.sale_date) as sale_date
                FROM sales s
                JOIN products p ON s.product_id = p.id
                WHERE DATE(s.sale_date) BETWEEN ? AND ?
                GROUP BY p.id
                ORDER BY total_sales DESC
            ''', (start_date, end_date))
        
        sales_data = c.fetchall()
        
        # Get total sales amount
        if report_type == 'daily':
            c.execute('SELECT SUM(total_price) FROM sales WHERE DATE(sale_date) = DATE("now")')
        elif report_type == 'monthly':
            c.execute('SELECT SUM(total_price) FROM sales WHERE strftime("%Y-%m", sale_date) = strftime("%Y-%m", "now")')
        else:
            c.execute('SELECT SUM(total_price) FROM sales WHERE DATE(sale_date) BETWEEN ? AND ?', 
                     (start_date, end_date))
        
        total_sales = c.fetchone()[0] or 0
        
        return render_template('admin_sales.html',
                             admin=session['admin'],
                             sales=sales_data,
                             total_sales=total_sales,
                             report_type=report_type,
                             start_date=start_date,
                             end_date=end_date)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/admin/orders')
def admin_orders():
    if 'admin' not in session:
        return redirect(url_for('admin_login'))
    
    period = request.args.get('period', 'daily')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    conn = sqlite3.connect('grocery.db')
    c = conn.cursor()
    
    try:
        # Base query
        query = '''
            SELECT 
                o.id as order_id,
                u.fullname as customer_name,
                u.mobile,
                o.order_date,
                o.delivery_charge,
                o.total_amount,
                GROUP_CONCAT(p.name || ' (x' || s.quantity || ')') as products
            FROM orders o
            JOIN users u ON o.user_id = u.id
            JOIN sales s ON o.id = s.order_id
            JOIN products p ON s.product_id = p.id
        '''
        
        # Add date filtering based on period
        if period == 'daily':
            query += " WHERE DATE(o.order_date) = DATE('now')"
        elif period == 'weekly':
            query += " WHERE DATE(o.order_date) >= DATE('now', '-7 days')"
        elif period == 'monthly':
            query += " WHERE strftime('%Y-%m', o.order_date) = strftime('%Y-%m', 'now')"
        elif period == 'custom' and start_date and end_date:
            query += " WHERE DATE(o.order_date) BETWEEN ? AND ?"
        
        query += " GROUP BY o.id ORDER BY o.order_date DESC"
        
        # Execute query with parameters if custom date range
        if period == 'custom' and start_date and end_date:
            c.execute(query, (start_date, end_date))
        else:
            c.execute(query)
        
        # Convert to list of dictionaries for easier template handling
        orders = [
            {
                'order_id': row[0],
                'customer_name': row[1],
                'mobile': row[2],
                'order_date': datetime.strptime(row[3], '%Y-%m-%d %H:%M:%S').strftime('%Y-%m-%d %I:%M %p'),
                'delivery_charge': row[4],
                'total_amount': row[5],
                'products': row[6].split(',') if row[6] else []
            }
            for row in c.fetchall()
        ]
        
        # Calculate total amount
        total_amount = sum(order['total_amount'] for order in orders)
        
        return render_template('admin_orders.html',
                             admin=session['admin'],
                             orders=orders,
                             total_amount=total_amount,
                             period=period,
                             start_date=start_date,
                             end_date=end_date)
    except Exception as e:
        print(f"Error in admin_orders: {str(e)}")  # Add debug print
        return str(e), 500
    finally:
        conn.close()

@app.route('/admin/product/<int:product_id>')
def get_product(product_id):
    if 'admin' not in session:
        return jsonify({'success': False, 'message': 'Not authorized'})
    
    conn = sqlite3.connect('grocery.db')
    c = conn.cursor()
    
    try:
        c.execute('SELECT id, name, price, category, image, stock, barcode FROM products WHERE id = ?', (product_id,))
        product = c.fetchone()
        
        if product:
            return jsonify({
                'success': True,
                'product': {
                    'id': product[0],
                    'name': product[1],
                    'price': product[2],
                    'category': product[3],
                    'image': product[4],
                    'stock': product[5],
                    'barcode': product[6]
                }
            })
        else:
            return jsonify({'success': False, 'message': 'Product not found'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})
    finally:
        conn.close()

@app.route('/admin/product/search-barcode/<barcode>')
def search_product_by_barcode(barcode):
    if 'admin' not in session:
        return jsonify({'success': False, 'message': 'Not authorized'})
    
    conn = sqlite3.connect('grocery.db')
    c = conn.cursor()
    
    try:
        c.execute('SELECT id, name, price, category, image, stock, barcode FROM products WHERE barcode = ?', (barcode,))
        product = c.fetchone()
        
        if product:
            return jsonify({
                'success': True,
                'product': {
                    'id': product[0],
                    'name': product[1],
                    'price': product[2],
                    'category': product[3],
                    'image': product[4],
                    'stock': product[5],
                    'barcode': product[6]
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Product not found'
            })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})
    finally:
        conn.close()

if __name__ == '__main__':
    init_db()
    app.run(debug=True)