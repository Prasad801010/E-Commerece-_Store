+-------------+       +----------------+       +-------------+
|   Admin     |       |   Products     |       |   Users    |
+-------------+       +----------------+       +-------------+
| id (PK)     |       | id (PK)        |       | id (PK)    |
| username    |1      | name           |       | fullname   |
| password    |------<| price          |       | mobile     |
+-------------+       | category       |       | email      |
                      | image          |       +-------------+
                      | stock          |           |
                      | barcode        |           |
                      +----------------+           |
                           |                      |
                           |                      |
                      +----------------+          |
                      |    Cart        |          |
                      +----------------+          |
                      | id (PK)        |          |
                      | user_id (FK)   |<---------+
                      | product_id (FK)|<---------+
                      | quantity       |          |
                      +----------------+          |
                           |                      |
                           |                      |
                      +----------------+          |
                      |   Orders       |          |
                      +----------------+          |
                      | id (PK)        |          |
                      | user_id (FK)   |<---------+
                      | order_date     |          |
                      | delivery_charge|          |
                      | total_amount   |          |
                      +----------------+          |
                           |                      |
                           |                      |
                      +----------------+          |
                      |   Sales        |          |
                      +----------------+          |
                      | id (PK)        |          |
                      | order_id (FK)  |<---------+
                      | user_id (FK)   |<---------+
                      | product_id (FK)|<---------+
                      | quantity       |          |
                      | price_per_unit |          |
                      | total_price    |          |
                      | sale_date      |          |
                      +----------------+

Entity Relationships:
1. Admin → Products: One-to-Many (One admin can manage many products)
2. Users → Cart: One-to-Many (One user can have many cart items)
3. Products → Cart: One-to-Many (One product can be in many carts)
4. Users → Orders: One-to-Many (One user can have many orders)
5. Orders → Sales: One-to-Many (One order can have many sales entries)
6. Products → Sales: One-to-Many (One product can be sold many times)
7. Users → Sales: One-to-Many (One user can have many sales entries)

Key Attributes:
- All entities have a primary key (PK)
- Foreign keys (FK) establish relationships between tables
- Timestamps track order and sale dates
- Monetary values are stored as floats
- Stock and quantities are stored as integers
- Images are stored as file paths
- Email addresses are stored in the Users table for OTP authentication
- Mobile numbers are kept for user identification and potential future use
- Product barcodes enable quick product lookup during inventory management
