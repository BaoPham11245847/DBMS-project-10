# Delivery Service Management System (DSMS)

A robust, database-driven console application designed to streamline the core operations of a delivery company. This system replaces manual tracking with a centralized digital platform that enhances operational efficiency, enforces data security, and automates workflows from order placement to final cost reconciliation.

##  Features

* **Secure Customer Management:** Manages customer profiles with built-in AES-128 encryption for sensitive personally identifiable information (PII) like phone numbers.
* **Transaction-Safe Dispatching:** Uses SQL stored procedures with row-level locking (`SELECT ... FOR UPDATE`) to prevent race conditions when assigning vehicles to deliveries.
* **Automated Status Tracking:** Utilizes MySQL database triggers to automatically update order statuses the moment a delivery is dispatched.
* **Role-Based Access Control (RBAC):** Enforces the principle of least privilege with dedicated database roles for `managers`, `dispatchers`, and `accountants`.
* **Dynamic Financial Reporting:** Calculates itemized delivery expenses and generates formatted customer invoices with surcharges and VAT calculations.

##  Technology Stack

* **Database:** MySQL 8.0
* **Backend Logic:** Python 3
* **Database Driver:** `mysql-connector-python`

##  Prerequisites

Before running this project, ensure you have the following installed:
* [MySQL Server](https://dev.mysql.com/downloads/mysql/) (8.0 or higher)
* [Python](https://www.python.org/downloads/) (3.8 or higher)
* `pip` (Python package installer)

##  Installation and Setup


