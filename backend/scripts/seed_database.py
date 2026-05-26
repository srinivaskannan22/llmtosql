import sys
import os
from sqlalchemy import text

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.app.db.session import engine, SessionLocal
from backend.app.core.logging import logger

def seed_enterprise_tables():
    logger.info("Initializing tables...")
    db = SessionLocal()
    
    try:
        db.execute(text("""
            CREATE TABLE IF NOT EXISTS customers (
                customer_id INTEGER PRIMARY KEY,
                customer_name VARCHAR(255) NOT NULL,
                email VARCHAR(255) UNIQUE,
                phone VARCHAR(50),
                credit_limit NUMERIC(15,2),
                status VARCHAR(50),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """))

        db.execute(text("""
            CREATE TABLE IF NOT EXISTS vendors (
                vendor_id INTEGER PRIMARY KEY,
                vendor_name VARCHAR(255) NOT NULL,
                contact_name VARCHAR(150),
                phone VARCHAR(50),
                payment_terms VARCHAR(50),
                rating DECIMAL(3,2)
            );
        """))

        db.execute(text("""
            CREATE TABLE IF NOT EXISTS invoices (
                invoice_id INTEGER PRIMARY KEY,
                invoice_number VARCHAR(100) NOT NULL UNIQUE,
                customer_id INTEGER REFERENCES customers(customer_id),
                amount NUMERIC(15,2) NOT NULL,
                paid_amount NUMERIC(15,2) DEFAULT 0,
                status VARCHAR(50) NOT NULL,
                due_date DATE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """))

        db.execute(text("""
            CREATE TABLE IF NOT EXISTS payments (
                payment_id INTEGER PRIMARY KEY,
                invoice_id INTEGER REFERENCES invoices(invoice_id),
                vendor_id INTEGER REFERENCES vendors(vendor_id),
                amount NUMERIC(15,2) NOT NULL,
                payment_date TIMESTAMP,
                due_date DATE,
                payment_method VARCHAR(50)
            );
        """))

        db.execute(text("""
            CREATE TABLE IF NOT EXISTS products (
                product_id INTEGER PRIMARY KEY,
                product_name VARCHAR(255) NOT NULL,
                sku VARCHAR(100) UNIQUE,
                unit_price NUMERIC(12,2),
                cost_price NUMERIC(12,2),
                vendor_id INTEGER REFERENCES vendors(vendor_id)
            );
        """))

        db.execute(text("""
            CREATE TABLE IF NOT EXISTS inventory (
                inventory_id INTEGER PRIMARY KEY,
                product_id INTEGER REFERENCES products(product_id),
                warehouse_location VARCHAR(100),
                quantity_on_hand INTEGER,
                reorder_level INTEGER
            );
        """))

        db.execute(text("""
            CREATE TABLE IF NOT EXISTS departments (
                department_id INTEGER PRIMARY KEY,
                department_name VARCHAR(100) NOT NULL,
                budget NUMERIC(15,2)
            );
        """))

        db.execute(text("""
            CREATE TABLE IF NOT EXISTS employees (
                employee_id INTEGER PRIMARY KEY,
                first_name VARCHAR(100),
                last_name VARCHAR(100),
                department_id INTEGER REFERENCES departments(department_id),
                hire_date DATE,
                job_title VARCHAR(150)
            );
        """))

        db.execute(text("DELETE FROM customers;"))
        db.execute(text("""
            INSERT INTO customers (customer_id, customer_name, email, phone, credit_limit, status) VALUES
            (1, 'Apex Global Industries', 'billing@apexglobal.com', '1-800-555-0199', 2500000.00, 'active'),
            (2, 'Zenith Tech Corp', 'accounts@zenithtech.net', '1-888-555-0241', 1500000.00, 'active'),
            (3, 'Quantum Software Solutions', 'ap@quantumsoftware.com', '1-800-555-0988', 500000.00, 'under_review'),
            (4, 'Vortex Energy Solutions', 'finance@vortexenergy.com', '1-866-555-8274', 5000000.00, 'active'),
            (5, 'Prime Distribution LLC', 'payables@primedist.com', '1-800-555-3810', 950000.00, 'active'),
            (6, 'Horizon Infra Group', 'invoices@horizoninfra.com', '1-800-555-7281', 1200000.00, 'suspended')
        """))

        db.execute(text("DELETE FROM vendors;"))
        db.execute(text("""
            INSERT INTO vendors (vendor_id, vendor_name, contact_name, phone, payment_terms, rating) VALUES
            (1, 'Alpha Hardware Corp', 'John Miller', '555-0122', 'Net 30', 4.5),
            (2, 'BlueRidge Manufacturing', 'Sara Connor', '555-0188', 'Net 60', 3.8),
            (3, 'Apex Marketing Group', 'David Vance', '555-0199', 'Due on Receipt', 4.2),
            (4, 'Stellar Logistics Ltd', 'Karen G.', '555-0211', 'Net 30', 2.9),
            (5, 'Pinnacle Office Supplies', 'Mark Wahl', '555-0300', 'Net 30', 4.9)
        """))

        db.execute(text("DELETE FROM invoices;"))
        db.execute(text("""
            INSERT INTO invoices (invoice_id, invoice_number, customer_id, amount, paid_amount, status, due_date, created_at) VALUES
            (101, 'INV-2026-041', 1, 350000.00, 350000.00, 'paid', '2026-04-10', '2026-03-10 09:00:00'),
            (102, 'INV-2026-042', 1, 750000.00, 0.00, 'unpaid', '2026-04-15', '2026-03-15 10:30:00'),
            (103, 'INV-2026-043', 2, 280000.00, 280000.00, 'paid', '2026-04-20', '2026-03-20 11:00:00'),
            (104, 'INV-2026-044', 3, 150000.00, 50000.00, 'partially_paid', '2026-04-25', '2026-03-25 14:00:00'),
            (105, 'INV-2026-045', 4, 1200000.00, 1200000.00, 'paid', '2026-04-30', '2026-03-30 16:30:00'),
            (109, 'INV-2026-049', 2, 620000.00, 0.00, 'unpaid', '2026-04-20', '2026-04-01 10:00:00'),
            (115, 'INV-2026-055', 3, 890000.00, 0.00, 'unpaid', '2026-05-02', '2026-04-02 11:30:00'),
            (121, 'INV-2026-061', 4, 540000.00, 0.00, 'unpaid', '2026-05-10', '2026-04-10 13:00:00'),
            (130, 'INV-2026-070', 5, 1850000.00, 0.00, 'unpaid', '2026-05-25', '2026-04-25 09:00:00'),
            (131, 'INV-2026-071', 6, 1240000.00, 0.00, 'unpaid', '2026-05-28', '2026-04-28 10:00:00')
        """))

        db.execute(text("DELETE FROM payments;"))
        db.execute(text("""
            INSERT INTO payments (payment_id, invoice_id, vendor_id, amount, payment_date, due_date, payment_method) VALUES
            (201, 101, NULL, 350000.00, '2026-04-09 11:00:00', '2026-04-10', 'Wire Transfer'),
            (202, 103, NULL, 280000.00, '2026-04-18 15:30:00', '2026-04-20', 'ACH'),
            (203, 104, NULL, 50000.00, '2026-04-24 10:15:00', '2026-04-25', 'Check'),
            (204, 105, NULL, 1200000.00, '2026-04-28 16:45:00', '2026-04-30', 'ACH'),
            (205, NULL, 1, 45000.00, '2026-05-15 09:30:00', '2026-05-12', 'Wire Transfer'),
            (206, NULL, 4, 115000.00, '2026-05-20 14:00:00', '2026-05-06', 'ACH'),
            (207, NULL, 2, 78000.00, '2026-05-22 11:00:00', '2026-05-12', 'Check')
        """))

        db.execute(text("DELETE FROM products;"))
        db.execute(text("""
            INSERT INTO products (product_id, product_name, sku, unit_price, cost_price, vendor_id) VALUES
            (1, 'Industrial Steel Pipe 10ft', 'SKU-PIPE-001', 120.00, 80.00, 2),
            (2, 'Heavy Duty Valve Controller', 'SKU-VALVE-012', 450.00, 290.00, 1),
            (3, 'Corporate Desk Supplies Kit', 'SKU-SUPP-831', 35.00, 18.00, 5),
            (4, 'Fleet Delivery Transport Cage', 'SKU-CAGE-910', 850.00, 540.00, 4)
        """))

        db.execute(text("DELETE FROM inventory;"))
        db.execute(text("""
            INSERT INTO inventory (inventory_id, product_id, warehouse_location, quantity_on_hand, reorder_level) VALUES
            (1, 1, 'WH-East', 1500, 300),
            (2, 2, 'WH-Central', 340, 50),
            (3, 3, 'WH-East', 80, 100),
            (4, 4, 'WH-West', 12, 15)
        """))

        db.execute(text("DELETE FROM departments;"))
        db.execute(text("""
            INSERT INTO departments (department_id, department_name, budget) VALUES
            (1, 'Engineering', 25000000.00),
            (2, 'Sales & Marketing', 12000000.00),
            (3, 'Finance & AP', 4500000.00),
            (4, 'Logistics & Warehouse', 8000000.00)
        """))

        db.execute(text("DELETE FROM employees;"))
        db.execute(text("""
            INSERT INTO employees (employee_id, first_name, last_name, department_id, hire_date, job_title) VALUES
            (1, 'Alice', 'Smith', 1, '2023-01-15', 'Senior Software Engineer'),
            (2, 'Bob', 'Jones', 2, '2024-03-01', 'Lead Account Executive'),
            (3, 'Charlie', 'Brown', 3, '2022-06-10', 'Senior AP Accountant'),
            (4, 'Diana', 'Prince', 4, '2021-11-15', 'Warehouse Manager'),
            (5, 'Evan', 'Wright', 1, '2025-02-18', 'Junior QA Analyst')
        """))

        db.commit()
        logger.info("Database seeded successfully.")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Seeding error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_enterprise_tables()
