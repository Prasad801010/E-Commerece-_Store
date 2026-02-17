                   +-------------------+
                   |     Customer      |
                   +--------+----------+
                            |
                            v
+---------------+    +------+-------+    +-----------------+
| Login/Register+--->+   Flask App  +--->+ Database        |
+---------------+    |              |    | - Users         |
                     |              |    | - Products      |
+---------------+    |              |    | - Cart          |
| View Products +<---+              |    | - Orders        |
+---------------+    |              |    | - Sales         |
                     |              |    +-----------------+
+---------------+    |              |            ^
| Shopping Cart +--->+              |            |
+---------------+    |              |    +-----------------+
                     |              +--->+ Email Service    |
+---------------+    |              |    | - OTP Delivery  |
| Place Order   +--->+              |    +-----------------+
+---------------+    +--------------+
                            ^
                            |
+---------------+           |
| Admin Panel   +-----------+
+---------------+

External Entities:
1. Customer: End user who browses and purchases products
2. Admin: System administrator who manages products and views reports
3. Email Service: External service for OTP delivery

Processes:
1. Login/Register: Handles user authentication with email OTP verification
2. View Products: Displays available products to customers
3. Shopping Cart: Manages product selection and quantities
4. Place Order: Processes customer orders
5. Admin Panel: Manages products and views sales reports

Data Stores:
1. Users: Stores customer information including email addresses
2. Products: Stores product catalog with inventory management
3. Cart: Stores shopping cart items
4. Orders: Stores order information
5. Sales: Stores sales transaction data

Data Flows:
1. Customer → Login/Register → App: User credentials and email address
2. App → Email Service: OTP generation and delivery
3. Email Service → Customer: OTP delivery via email
4. App → View Products → Customer: Product listings
5. Customer → Shopping Cart → App: Cart modifications
6. Customer → Place Order → App: Order details
7. App → Database: Store/retrieve all data
8. Admin → Admin Panel → App: Product management
9. App → Admin Panel → Admin: Sales reports

Additional Notes:
- The application uses Flask web framework
- SQLite database for data storage
- Gmail SMTP server for email OTP delivery
- Static file storage for product images
- Session-based user authentication
- Real-time cart updates
- Order processing with delivery charge calculation
- Sales tracking and reporting
- UPI payment QR code generation for transactions