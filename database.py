
import os
import mysql.connector

# MySQL configuration
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": os.environ.get("DB_PASSWORD"),
    "database": "shopease"
}

def get_db_connection():
    if not DB_CONFIG["password"]:
        raise ValueError(
            "DB_PASSWORD is not set. Set your MySQL password first."
        )

    return mysql.connector.connect(**DB_CONFIG)

def initialize_database():

    if not DB_CONFIG["password"]:
        raise ValueError("Please set DB_PASSWORD first.")

    connection = mysql.connector.connect(
        host=DB_CONFIG["host"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"]
    )

    cursor = connection.cursor()

    cursor.execute("CREATE DATABASE IF NOT EXISTS shopease")
    cursor.execute("USE shopease")

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(100) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            role VARCHAR(20) DEFAULT 'user'
        )
    """)

    # Products table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(150) NOT NULL,
            description TEXT,
            price DECIMAL(10,2) NOT NULL,
            image TEXT,
            category VARCHAR(100)
        )
    """)

    # Orders table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            total DECIMAL(10,2) NOT NULL,
            status VARCHAR(50) DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Order items table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INT AUTO_INCREMENT PRIMARY KEY,
            order_id INT NOT NULL,
            product_id INT NOT NULL,
            quantity INT NOT NULL,
            price DECIMAL(10,2) NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)

    # Insert sample products if the table is empty
    cursor.execute("SELECT COUNT(*) FROM products")
    count = cursor.fetchone()[0]

    if count == 0:
        products = [
            (
                "Wireless Headphones",
                "High-quality wireless headphones.",
                1999.00,
                "https://images.unsplash.com/photo-1505740420928-5e560c06d30e",
                "Electronics"
            ),
            (
                "Smart Watch",
                "Modern smartwatch with useful features.",
                2499.00,
                "https://images.unsplash.com/photo-1523275335684-37898b6baf30",
                "Electronics"
            ),
            (
                "Running Shoes",
                "Comfortable shoes for everyday use.",
                1799.00,
                "https://images.unsplash.com/photo-1542291026-7eec264c27ff",
                "Fashion"
            ),
            (
                "Backpack",
                "Stylish backpack for daily use.",
                999.00,
                "https://images.unsplash.com/photo-1553062407-98eeb64c6a62",
                "Accessories"
            ),
            (
                "Sunglasses",
                "Classic sunglasses design.",
                799.00,
                "https://images.unsplash.com/photo-1511499767150-a48a237f0083",
                "Fashion"
            ),
            (
                "Bluetooth Speaker",
                "Portable speaker with clear sound.",
                1499.00,
                "https://images.unsplash.com/photo-1608043152269-423dbba4e7e1",
                "Electronics"
            )
        ]

        cursor.executemany("""
            INSERT INTO products
            (name, description, price, image, category)
            VALUES (%s, %s, %s, %s, %s)
        """, products)

    connection.commit()
    cursor.close()
    connection.close()

    print("Database initialized successfully!")