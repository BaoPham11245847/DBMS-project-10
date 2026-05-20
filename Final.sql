CREATE DATABASE DeliveryManagementSystem;
USE DeliveryManagementSystem;

-- 1. Customers Table (Encrypted PhoneNumber)
CREATE TABLE Customers (
    CustomerID INT AUTO_INCREMENT PRIMARY KEY,
    CustomerName VARCHAR(100) NOT NULL,
    PhoneNumber VARBINARY(255) NOT NULL, 
    Address VARCHAR(255) NOT NULL
);

-- 2. Vehicles Table
CREATE TABLE Vehicles (
    VehicleID INT AUTO_INCREMENT PRIMARY KEY,
    VehicleType VARCHAR(50) NOT NULL,
    LicensePlate VARCHAR(20) UNIQUE NOT NULL,
    IsAvailable BOOLEAN DEFAULT TRUE
);

-- 3. Orders Table
CREATE TABLE Orders (
    OrderID INT AUTO_INCREMENT PRIMARY KEY,
    CustomerID INT NOT NULL,
    OrderDate DATETIME DEFAULT CURRENT_TIMESTAMP,
    Status VARCHAR(50) DEFAULT 'Pending',
    FOREIGN KEY (CustomerID) REFERENCES Customers(CustomerID) ON DELETE CASCADE
);

-- 4. Deliveries Table
CREATE TABLE Deliveries (
    DeliveryID INT AUTO_INCREMENT PRIMARY KEY,
    OrderID INT NOT NULL,
    VehicleID INT NOT NULL,
    DeliveryDate DATETIME,
    FOREIGN KEY (OrderID) REFERENCES Orders(OrderID) ON DELETE CASCADE,
    FOREIGN KEY (VehicleID) REFERENCES Vehicles(VehicleID) ON DELETE RESTRICT
);

-- 5. Expenses Table
CREATE TABLE Expenses (
    ExpenseID INT AUTO_INCREMENT PRIMARY KEY,
    DeliveryID INT NOT NULL,
    ExpenseType VARCHAR(50) NOT NULL,
    Amount DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (DeliveryID) REFERENCES Deliveries(DeliveryID) ON DELETE CASCADE
);


-- Inserting Data
INSERT INTO Customers (CustomerName, PhoneNumber, Address) VALUES 
('Nguyen Van A', AES_ENCRYPT('0912345678', 'very_secret_key'), '111 Hoan Kiem, Hanoi'),
('Nguyen Van B', AES_ENCRYPT('0987654321', 'very_secret_key'), '222 Ba Dinh, Hanoi'),
('Nguyen Van C', AES_ENCRYPT('0911111111', 'very_secret_key'), '333 Hai Ba Trung, Hanoi'),
('Nguyen Van D', AES_ENCRYPT('0922222222', 'very_secret_key'), '444 Cau Giay, Hanoi'),
('Nguyen Van E', AES_ENCRYPT('0933333333', 'very_secret_key'), '555 Dong Da, Hanoi');


INSERT INTO Vehicles (VehicleType, LicensePlate, IsAvailable) VALUES 
('Truck', '29C-11111', TRUE), ('Van', '29C-22222', TRUE), 
('Motorbike', '29C-33333', TRUE), ('Truck', '29C-44444', FALSE), 
('Van', '29C-55555', TRUE);


INSERT INTO Orders (CustomerID, OrderDate, Status) VALUES 
(1, '2026-05-18 10:00:00', 'Pending'), (2, '2026-05-18 10:00:00', 'Dispatched'), 
(3, '2026-05-18 10:00:00', 'Pending'), (4, '2026-05-18 10:00:00', 'Delivered'), 
(5, '2026-05-18 10:00:00', 'Pending');

INSERT INTO Deliveries (OrderID, VehicleID, DeliveryDate) VALUES 
(1, 1, '2026-05-20 12:00:00'), (2, 2, '2026-05-20 12:00:00'),
(3, 3, '2026-05-20 12:00:00'), (4, 4, '2026-05-20 12:00:00'),
(5, 5, '2026-05-20 12:00:00');

INSERT INTO Expenses (DeliveryID, ExpenseType, Amount) VALUES 
(1, 'Fuel', 150000.00), (1, 'Toll', 35000.00), 
(2, 'Fuel', 50000.00), (2, 'Handling', 20000.00);


CREATE INDEX idx_order_status ON Orders(Status);
CREATE INDEX idx_vehicle_availability ON Vehicles(IsAvailable);
CREATE VIEW vw_CurrentDeliveries AS
SELECT 
    d.DeliveryID, 
    o.OrderID, 
    c.CustomerName, 
    CAST(AES_DECRYPT(c.PhoneNumber, 'very_secret_key') AS CHAR) AS DecryptedPhone,
    v.LicensePlate, 
    d.DeliveryDate, 
    o.Status
FROM Deliveries d
JOIN Orders o ON d.OrderID = o.OrderID
JOIN Customers c ON o.CustomerID = c.CustomerID
JOIN Vehicles v ON d.VehicleID = v.VehicleID
WHERE o.Status != 'Delivered';

DELIMITER //
CREATE PROCEDURE AssignDelivery(
    IN p_OrderID INT, 
    IN p_VehicleID INT, 
    IN p_DeliveryDate DATETIME
)
BEGIN
    DECLARE v_available BOOLEAN;
    
    START TRANSACTION;
    
    SELECT IsAvailable INTO v_available FROM Vehicles WHERE VehicleID = p_VehicleID FOR UPDATE;
    
    IF v_available = TRUE THEN
        INSERT INTO Deliveries (OrderID, VehicleID, DeliveryDate) 
        VALUES (p_OrderID, p_VehicleID, p_DeliveryDate);
        
        UPDATE Vehicles SET IsAvailable = FALSE WHERE VehicleID = p_VehicleID;
        
        COMMIT; 
    ELSE
        ROLLBACK; 
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Vehicle is not available.';
    END IF;
END //
DELIMITER ;

DELIMITER //
CREATE TRIGGER trg_AfterDeliveryAssignment
AFTER INSERT ON Deliveries
FOR EACH ROW
BEGIN
    UPDATE Orders 
    SET Status = 'Dispatched' 
    WHERE OrderID = NEW.OrderID;
END //
DELIMITER ;

DELIMITER //
CREATE FUNCTION GetTotalDeliveryCost(p_DeliveryID INT) 
RETURNS DECIMAL(10,2)
DETERMINISTIC
BEGIN
    DECLARE total_cost DECIMAL(10,2);
    
    SELECT COALESCE(SUM(Amount), 0) INTO total_cost 
    FROM Expenses 
    WHERE DeliveryID = p_DeliveryID;
    
    RETURN total_cost;
END //
DELIMITER ;

-- Create Roles
CREATE ROLE 'manager', 'dispatcher', 'accountant';

-- Manager: Full access to all tables
GRANT ALL PRIVILEGES ON DeliveryManagementSystem.* TO 'manager';

-- Dispatcher: Can manage orders, deliveries, and vehicles, but cannot see expenses or alter schema
GRANT SELECT, INSERT, UPDATE ON DeliveryManagementSystem.Orders TO 'dispatcher';
GRANT SELECT, INSERT, UPDATE ON DeliveryManagementSystem.Deliveries TO 'dispatcher';
GRANT SELECT, UPDATE ON DeliveryManagementSystem.Vehicles TO 'dispatcher';
GRANT SELECT ON DeliveryManagementSystem.vw_CurrentDeliveries TO 'dispatcher';
GRANT EXECUTE ON PROCEDURE DeliveryManagementSystem.AssignDelivery TO 'dispatcher';

-- Accountant: Can only view deliveries and manage expenses
GRANT SELECT ON DeliveryManagementSystem.Deliveries TO 'accountant';
GRANT SELECT, INSERT, UPDATE, DELETE ON DeliveryManagementSystem.Expenses TO 'accountant';
GRANT EXECUTE ON FUNCTION DeliveryManagementSystem.GetTotalDeliveryCost TO 'accountant';

-- Assign Roles to Actual Userscustomers
CREATE USER 'manager_user'@'localhost' IDENTIFIED BY 'StrongPass1!';
CREATE USER 'dispatch_user'@'localhost' IDENTIFIED BY 'StrongPass2!';
CREATE USER 'acct_user'@'localhost' IDENTIFIED BY 'StrongPass3!';

GRANT 'manager' TO 'manager_user'@'localhost';
GRANT 'dispatcher' TO 'dispatch_user'@'localhost';
GRANT 'accountant' TO 'acct_user'@'localhost';

-- Apply roles upon login
SET DEFAULT ROLE ALL TO 'manager_user'@'localhost', 'dispatch_user'@'localhost', 'acct_user'@'localhost';


