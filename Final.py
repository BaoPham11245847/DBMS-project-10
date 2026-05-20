import mysql.connector
from mysql.connector import Error
import os
from datetime import datetime

# Securely retrieve database credentials and keys
db_user = env('DB_USER', 'manager_user') 
db_password = os.getenv('DB_PASSWORD', 'StrongPass1!') 
encryption_key = os.getenv('DB_ENCRYPTION_KEY', 'very_secret_key') 

def create_connection():
    """Creates and returns a secure database connection."""
    try:
        connection = mysql.connector.connect(
            host='localhost',
            database='DeliveryManagementSystem',
            user=db_user,
            password=db_password
        )
        return connection
    except Error as e:
        print(f"\n[!] Database Connection Error: '{e}'")
        return None

# Core Functions

def secure_add_customer(name, phone, address):
    connection = create_connection()
    if connection:
        try:
            cursor = connection.cursor()
            query = """
                INSERT INTO Customers (CustomerName, PhoneNumber, Address) 
                VALUES (%s, AES_ENCRYPT(%s, %s), %s)
            """
            values = (name, phone, encryption_key, address) 
            cursor.execute(query, values)
            connection.commit()
            print(f"\n[+] Success: Customer '{name}' added successfully.")
        except Error as e:
            print(f"\n[!] Failed to add customer: {e}")
        finally:
            cursor.close()
            connection.close()

def update_customer_profile(customer_id):
    """Updates an existing customer's profile securely."""
    connection = create_connection()
    if connection:
        try:
            cursor = connection.cursor()
            
            # Check if the customer actually exists
            cursor.execute("SELECT CustomerName FROM Customers WHERE CustomerID = %s", (customer_id,))
            if not cursor.fetchone():
                print(f"\n[!] Customer ID {customer_id} not found.")
                return

            print(f"\n--- Updating Profile for Customer {customer_id} ---")
            print("(Leave a field blank and press Enter to keep current value)")
            
            new_name = input("Enter new Name: ").strip()
            new_phone = input("Enter new Phone: ").strip()
            new_address = input("Enter new Address: ").strip()

            # Build the SQL query based on what the user entered
            updates = []
            values = []

            if new_name:
                updates.append("CustomerName = %s")
                values.append(new_name)
            if new_phone:
                updates.append("PhoneNumber = AES_ENCRYPT(%s, %s)")
                values.extend([new_phone, encryption_key])
            if new_address:
                updates.append("Address = %s")
                values.append(new_address)

            # If the user pressed Enter for everything, cancel the update
            if not updates:
                print("\n[-] No changes detected. Profile update cancelled.")
                return

            # Construct the final SQL query and append the CustomerID at the end for the WHERE clause
            query = f"UPDATE Customers SET {', '.join(updates)} WHERE CustomerID = %s"
            values.append(customer_id)

            cursor.execute(query, tuple(values))
            connection.commit()
            print(f"\n[+] Success: Customer {customer_id}'s profile has been updated.")

        except Error as e:
            print(f"\n[!] Failed to update customer: {e}")
        finally:
            cursor.close()
            connection.close()            

def create_order(customer_id):
    connection = create_connection()
    if connection:
        try:
            cursor = connection.cursor()
            query = "INSERT INTO Orders (CustomerID) VALUES (%s)"
            cursor.execute(query, (customer_id,))
            connection.commit()
            print(f"\n[+] Success: Order created successfully. Order ID: {cursor.lastrowid}")
        except Error as e:
            print(f"\n[!] Failed to create order: {e}")
        finally:
            cursor.close()
            connection.close()

def update_order_status(order_id):
    """Updates the status of an existing order."""
    connection = create_connection()
    if connection:
        try:
            cursor = connection.cursor()
            
            # Check if the order exists and show its current status
            cursor.execute("SELECT Status FROM Orders WHERE OrderID = %s", (order_id,))
            result = cursor.fetchone()
            
            if not result:
                print(f"\n[!] Order ID {order_id} not found.")
                return

            current_status = result[0]
            print(f"\n--- Updating Status for Order {order_id} ---")
            print(f"Current Status: '{current_status}'")
            print("Available Statuses: 1. Pending | 2. Dispatched | 3. Delivered | 4. Cancelled")
            
            status_choice = input("Select new status (1-4) or press Enter to cancel: ").strip()
            
            status_map = {
                '1': 'Pending',
                '2': 'Dispatched',
                '3': 'Delivered',
                '4': 'Cancelled'
            }

            if status_choice in status_map:
                new_status = status_map[status_choice]
                
                # Update the order
                cursor.execute("UPDATE Orders SET Status = %s WHERE OrderID = %s", (new_status, order_id))
                connection.commit()
                print(f"\n[+] Success: Order {order_id} status updated to '{new_status}'.")
            elif status_choice == '':
                print("\n[-] Update cancelled.")
            else:
                print("\n[!] Invalid selection. Update cancelled.")

        except Error as e:
            print(f"\n[!] Failed to update order status: {e}")
        finally:
            cursor.close()
            connection.close()

def assign_delivery(order_id, vehicle_id, delivery_date):
    connection = create_connection()
    if connection:
        try:
            cursor = connection.cursor()
            # Calling the Stored Procedure created in Final.sql
            cursor.callproc('AssignDelivery', (order_id, vehicle_id, delivery_date))
            connection.commit()
            print(f"\n[+] Success: Vehicle {vehicle_id} successfully assigned to Order {order_id}.")
        except Error as e:
            print(f"\n[!] Delivery Assignment Failed: {e}")
        finally:
            cursor.close()
            connection.close()

def view_current_deliveries():
    connection = create_connection()
    if connection:
        try:
            cursor = connection.cursor()
            # Querying the View created in Final.sql
            query = "SELECT * FROM vw_CurrentDeliveries ORDER BY DeliveryID ASC"
            cursor.execute(query)
            records = cursor.fetchall()
            
            print("\n--- Current Active Deliveries ---")
            print(f"{'Del. ID':<10} | {'Order ID':<10} | {'Customer':<15} | {'Phone':<12} | {'Plate':<12} | {'Status':<10}")
            print("-" * 80)
            
            if not records:
                print("No active deliveries found.")
            else:
                for row in records:
                    print(f"{row[0]:<10} | {row[1]:<10} | {row[2]:<15} | {row[3]:<12} | {row[4]:<12} | {row[6]:<10}")
        except Error as e:
            print(f"\n[!] Failed to retrieve deliveries: {e}")
        finally:
            cursor.close()
            connection.close()

def generate_cost_report(delivery_id):
    connection = create_connection()
    if connection:
        try:
            cursor = connection.cursor()
            # Calling the User-Defined Function created in Final.sql
            cursor.execute("SELECT GetTotalDeliveryCost(%s)", (delivery_id,))
            total_cost = cursor.fetchone()[0]
            
            if total_cost is None or total_cost == 0:
                print(f"\n[-] No expenses recorded for Delivery ID {delivery_id}.")
            else:
                print(f"\n[+] Total Cost Report for Delivery {delivery_id}: {total_cost:,.2f} VND")
                
                # Fetch breakdown
                cursor.execute("SELECT ExpenseType, Amount FROM Expenses WHERE DeliveryID = %s", (delivery_id,))
                breakdown = cursor.fetchall()
                print("    Breakdown:")
                for item in breakdown:
                    print(f"    - {item[0]}: {item[1]:,.2f} VND")
                    
        except Error as e:
            print(f"\n[!] Failed to generate cost report: {e}")
        finally:
            cursor.close()
            connection.close()

def generate_invoice(order_id):
    """Generates a formatted invoice for a specific order."""
    connection = create_connection()
    if connection:
        try:
            cursor = connection.cursor()
            
            # Fetch Order, Customer, and Delivery Details
            query_info = """
                SELECT 
                    o.OrderID, 
                    o.OrderDate, 
                    o.Status,
                    c.CustomerName, 
                    c.Address,
                    CAST(AES_DECRYPT(c.PhoneNumber, %s) AS CHAR) AS Phone,
                    d.DeliveryID, 
                    d.DeliveryDate
                FROM Orders o
                JOIN Customers c ON o.CustomerID = c.CustomerID
                LEFT JOIN Deliveries d ON o.OrderID = d.OrderID
                WHERE o.OrderID = %s
            """
            cursor.execute(query_info, (encryption_key, order_id))
            order_info = cursor.fetchone()
            
            if not order_info:
                print(f"\n[!] Order {order_id} not found.")
                return

            # Map the returned tuple to readable variables
            (o_id, o_date, status, c_name, c_address, c_phone, d_id, d_date) = order_info

            # Calculate Final Billed Amount
            base_fee = 50000.00 
            surcharge = 0.00
            
            # If the order has been dispatched/delivered, it has a DeliveryID to calculate costs
            if d_id:
                cursor.execute("SELECT GetTotalDeliveryCost(%s)", (d_id,))
                cost_result = cursor.fetchone()[0]
                if cost_result:
                    surcharge = float(cost_result) * 1.20 
            
            subtotal = base_fee + surcharge
            tax = subtotal * 0.10 # 10% Tax
            grand_total = subtotal + tax

        
            print("\n" + "="*55)
            print(f"{'DELIVERY SERVICE INVOICE':^55}")
            print("="*55)
            print(f"Order ID:      {o_id:05d}")
            print(f"Order Date:    {o_date}")
            print(f"Status:        {status}")
            print("-" * 55)
            print(f"Bill To:       {c_name}")
            print(f"Phone:         {c_phone}")
            print(f"Address:       {c_address}")
            if d_date:
                print(f"Delivery Date: {d_date}")
            print("-" * 55)
            print(f"{'Description':<35} | {'Amount (VND)':>15}")
            print("-" * 55)
            print(f"{'Base Delivery Fee':<35} | {base_fee:>15,.2f}")
            if surcharge > 0:
                print(f"{'Distance/Handling Surcharge':<35} | {surcharge:>15,.2f}")
            print("-" * 55)
            print(f"{'Subtotal':<35} | {subtotal:>15,.2f}")
            print(f"{'VAT (10%)':<35} | {tax:>15,.2f}")
            print("=" * 55)
            print(f"{'GRAND TOTAL':<35} | {grand_total:>15,.2f}")
            print("=" * 55 + "\n")

        except Error as e:
            print(f"\n[!] Failed to generate invoice: {e}")
        finally:
            cursor.close()
            connection.close()

# User Interface 
def main_menu():
    while True:
        print("\n" + "="*40)
        print("  DELIVERY SERVICE MANAGEMENT SYSTEM")
        print("="*40)
        print("1. Add/Update a New Customer")
        print("2. Create/Update an Order")
        print("3. Assign Vehicle to Delivery")
        print("4. View Active Delivery Dashboard")
        print("5. Generate Delivery Cost Report")
        print("6. Generate Customer Invoice") 
        print("7. Exit")
        print("="*40)
        
        choice = input("Select an option (1-7): ")
        
        if choice == '1':
            print("\n--- Customer Management ---")
            print("A. Add a New Customer")
            print("B. Update Existing Customer")
            sub_choice = input("Select A or B: ").strip().upper()
            
            if sub_choice == 'A':
                name = input("Enter Customer Name: ")
                phone = input("Enter Phone Number: ")
                address = input("Enter Address: ")
                secure_add_customer(name, phone, address)
            elif sub_choice == 'B':
                try:
                    cust_id = int(input("Enter the Customer ID to update: "))
                    update_customer_profile(cust_id)
                except ValueError:
                    print("\n[!] Invalid input. Customer ID must be a number.")
            else:
                print("\n[!] Invalid choice. Returning to main menu.")
            
        elif choice == '2':
            print("\n--- Order Management ---")
            print("A. Create a New Order")
            print("B. Update Order Status")
            sub_choice = input("Select A or B: ").strip().upper()
            
            if sub_choice == 'A':
                try:
                    cust_id = int(input("Enter Customer ID for this order: "))
                    create_order(cust_id)
                except ValueError:
                    print("\n[!] Invalid input. Customer ID must be a number.")
            elif sub_choice == 'B':
                try:
                    ord_id = int(input("Enter the Order ID to update: "))
                    update_order_status(ord_id)
                except ValueError:
                    print("\n[!] Invalid input. Order ID must be a number.")
            else:
                print("\n[!] Invalid choice. Returning to main menu.")
                
        elif choice == '3':
            try:
                order_id = int(input("Enter Order ID: "))
                vehicle_id = int(input("Enter Vehicle ID to assign: "))
                date_str = input("Enter Delivery Date (YYYY-MM-DD HH:MM:SS) or leave blank for now: ")
                
                if not date_str:
                    date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    
                assign_delivery(order_id, vehicle_id, date_str)
            except ValueError:
                print("\n[!] Invalid input. IDs must be numbers.")
                
        elif choice == '4':
            view_current_deliveries()
            
        elif choice == '5':
            try:
                del_id = int(input("Enter Delivery ID to calculate costs: "))
                generate_cost_report(del_id)
            except ValueError:
                print("\n[!] Invalid input. Delivery ID must be a number.")
                
        elif choice == '6': 
            try:
                ord_id = int(input("Enter Order ID to generate invoice: "))
                generate_invoice(ord_id)
            except ValueError:
                print("\n[!] Invalid input. Order ID must be a number.")
                
        elif choice == '7':
            print("\nExiting system. Goodbye!")
            break
        else:
            print("\n[!] Invalid choice. Please select a number between 1 and 7.")

if __name__ == "__main__":
    main_menu()