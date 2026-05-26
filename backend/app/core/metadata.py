from typing import Dict, Any

ENTERPRISE_METADATA: Dict[str, Dict[str, Any]] = {
    "customers": {
        "description": "Stores client profile data, contact details, corporate billing locations, and credit limits.",
        "primary_keys": ["customer_id"],
        "foreign_keys": [],
        "columns": [
            {"name": "customer_id", "type": "INTEGER", "description": "Auto-incrementing unique identifier for each customer client."},
            {"name": "customer_name", "type": "VARCHAR(255)", "description": "The registered legal corporate name of the customer client."},
            {"name": "email", "type": "VARCHAR(255)", "description": "Primary accounts payable or administrative contact email address."},
            {"name": "phone", "type": "VARCHAR(50)", "description": "Office phone number for accounting updates."},
            {"name": "credit_limit", "type": "NUMERIC(15,2)", "description": "Maximum outstanding invoice balance allowed for credit terms."},
            {"name": "status", "type": "VARCHAR(50)", "description": "Status of customer account: 'active', 'suspended', 'under_review'."},
            {"name": "created_at", "type": "TIMESTAMP", "description": "Date and time the account was registered."}
        ]
    },
    "vendors": {
        "description": "Stores suppliers and third-party vendor information supplying inventory items or machinery.",
        "primary_keys": ["vendor_id"],
        "foreign_keys": [],
        "columns": [
            {"name": "vendor_id", "type": "INTEGER", "description": "Auto-incrementing unique identifier for each supplier vendor."},
            {"name": "vendor_name", "type": "VARCHAR(255)", "description": "Standard business trade name of the supplier."},
            {"name": "contact_name", "type": "VARCHAR(150)", "description": "Account manager or main contact person name."},
            {"name": "phone", "type": "VARCHAR(50)", "description": "Direct contact phone number."},
            {"name": "payment_terms", "type": "VARCHAR(50)", "description": "Standard payment windows terms: 'Net 30', 'Net 60', 'Due on Receipt'."},
            {"name": "rating", "type": "DECIMAL(3,2)", "description": "Supplier score out of 5 based on delivery delays and item quality."}
        ]
    },
    "invoices": {
        "description": "Stores outbound invoices issued to customers for rendered products and professional services.",
        "primary_keys": ["invoice_id"],
        "foreign_keys": [
            {"column": "customer_id", "ref_table": "customers", "ref_column": "customer_id"}
        ],
        "columns": [
            {"name": "invoice_id", "type": "INTEGER", "description": "Unique serial identifier for the invoice."},
            {"name": "invoice_number", "type": "VARCHAR(100)", "description": "Formal alphanumeric invoice code: INV-YYYY-xxxx."},
            {"name": "customer_id", "type": "INTEGER", "description": "Foreign key reference linking to the associated client in customers."},
            {"name": "amount", "type": "NUMERIC(15,2)", "description": "The total gross payable billing amount in invoice local currency."},
            {"name": "paid_amount", "type": "NUMERIC(15,2)", "description": "Amount successfully paid toward the invoice balance so far."},
            {"name": "status", "type": "VARCHAR(50)", "description": "Collection status: 'paid', 'unpaid', 'partially_paid', 'voided', 'written_off'."},
            {"name": "due_date", "type": "DATE", "description": "Date by which the payment must be settled to avoid penalty delays."},
            {"name": "created_at", "type": "TIMESTAMP", "description": "Date the invoice was drafted and sent to the client."}
        ]
    },
    "payments": {
        "description": "Stores payments received from customers or outbound payments settled to supplier vendors.",
        "primary_keys": ["payment_id"],
        "foreign_keys": [
            {"column": "invoice_id", "ref_table": "invoices", "ref_column": "invoice_id"},
            {"column": "vendor_id", "ref_table": "vendors", "ref_column": "vendor_id"}
        ],
        "columns": [
            {"name": "payment_id", "type": "INTEGER", "description": "Unique tracking code for the payment event."},
            {"name": "invoice_id", "type": "INTEGER", "description": "Associated invoice ID if this is an incoming customer settlement (nullable)."},
            {"name": "vendor_id", "type": "INTEGER", "description": "Associated supplier vendor ID if this is an outbound payout (nullable)."},
            {"name": "amount", "type": "NUMERIC(15,2)", "description": "Actual liquid currency amount transferred."},
            {"name": "payment_date", "type": "TIMESTAMP", "description": "Date and time of physical bank transfer clearance."},
            {"name": "due_date", "type": "DATE", "description": "Payment due date (useful for tracking payment delays on outgoing supplier bills)."},
            {"name": "payment_method", "type": "VARCHAR(50)", "description": "Transaction clear method: 'ACH', 'Wire Transfer', 'Credit Card', 'Check'."}
        ]
    },
    "products": {
        "description": "Primary catalog of inventory items, equipment, and digital services offered for enterprise operations.",
        "primary_keys": ["product_id"],
        "foreign_keys": [
            {"column": "vendor_id", "ref_table": "vendors", "ref_column": "vendor_id"}
        ],
        "columns": [
            {"name": "product_id", "type": "INTEGER", "description": "Alphanumeric unique catalog code."},
            {"name": "product_name", "type": "VARCHAR(255)", "description": "Title designation of product."},
            {"name": "sku", "type": "VARCHAR(100)", "description": "Stock keeping unit identifier for inventory."},
            {"name": "unit_price", "type": "NUMERIC(12,2)", "description": "Base sale price list to customers."},
            {"name": "cost_price", "type": "NUMERIC(12,2)", "description": "Raw acquisition cost price from suppliers."},
            {"name": "vendor_id", "type": "INTEGER", "description": "Primary wholesale supplier vendor for this SKU."}
        ]
    },
    "inventory": {
        "description": "Tracks stock levels, warehouse coordinates, and safety buffer volumes.",
        "primary_keys": ["inventory_id"],
        "foreign_keys": [
            {"column": "product_id", "ref_table": "products", "ref_column": "product_id"}
        ],
        "columns": [
            {"name": "inventory_id", "type": "INTEGER", "description": "Unique entry row code."},
            {"name": "product_id", "type": "INTEGER", "description": "Catalog item in products table."},
            {"name": "warehouse_location", "type": "VARCHAR(100)", "description": "Warehouse zone name: 'WH-East', 'WH-West', 'WH-Central'."},
            {"name": "quantity_on_hand", "type": "INTEGER", "description": "Physically present count of products in stock."},
            {"name": "reorder_level", "type": "INTEGER", "description": "Stock count trigger that schedules auto purchase orders."}
        ]
    },
    "departments": {
        "description": "Defines corporate divisions, cost-center assignments, and administrative groups.",
        "primary_keys": ["department_id"],
        "foreign_keys": [],
        "columns": [
            {"name": "department_id", "type": "INTEGER", "description": "Auto ID code of department cost-center."},
            {"name": "department_name", "type": "VARCHAR(100)", "description": "Division name: 'Engineering', 'Sales', 'Finance', 'Logistics'."},
            {"name": "budget", "type": "NUMERIC(15,2)", "description": "Total annual operating budget allocation."}
        ]
    },
    "employees": {
        "description": "Personnel registry containing payroll settings, roles, and administrative links.",
        "primary_keys": ["employee_id"],
        "foreign_keys": [
            {"column": "department_id", "ref_table": "departments", "ref_column": "department_id"}
        ],
        "columns": [
            {"name": "employee_id", "type": "INTEGER", "description": "Unique staff registration code."},
            {"name": "first_name", "type": "VARCHAR(100)", "description": "Employee first name."},
            {"name": "last_name", "type": "VARCHAR(100)", "description": "Employee family name."},
            {"name": "department_id", "type": "INTEGER", "description": "Cost center identifier of employee in departments."},
            {"name": "hire_date", "type": "DATE", "description": "Official company onboarding date."},
            {"name": "job_title", "type": "VARCHAR(150)", "description": "Designation: 'Senior Accountant', 'Operations Manager', 'Lead Architect'."}
        ]
    }
}
