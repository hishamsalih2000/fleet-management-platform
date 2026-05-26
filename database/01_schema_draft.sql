-- ==========================================
-- 1. BUSINESS & ADMIN BLOCK
-- ==========================================
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'viewer') DEFAULT 'viewer'
);

CREATE TABLE customers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    company_name VARCHAR(100) NOT NULL,
    contact_email VARCHAR(100),
    contact_phone VARCHAR(20)
);

CREATE TABLE locations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    address VARCHAR(255) NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
);

CREATE TABLE services (
    id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    service_type VARCHAR(100) NOT NULL, -- e.g., 'Premium Support', 'Data Hosting'
    is_active BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
);

-- ==========================================
-- 2. HARDWARE CATALOG (From Manuals)
-- ==========================================
CREATE TABLE device_types (
    id INT AUTO_INCREMENT PRIMARY KEY,
    manufacturer VARCHAR(50) NOT NULL,
    model VARCHAR(50) NOT NULL,
    integrated_memory_gb DECIMAL(4,2),
    supports_rcm BOOLEAN DEFAULT FALSE,
    max_harmonics INT,
    default_ports VARCHAR(255) -- e.g., 'Modbus:502, HTTP:80'
);

-- ==========================================
-- 3. FLEET MANAGEMENT (The actual devices)
-- ==========================================
CREATE TABLE devices (
    id INT AUTO_INCREMENT PRIMARY KEY,
    device_type_id INT NOT NULL,
    location_id INT NOT NULL,
    serial_number VARCHAR(100) UNIQUE NOT NULL,
    mac_address VARCHAR(17) UNIQUE NOT NULL,
    ip_address VARCHAR(45),
    subnet_mask VARCHAR(45),
    gateway VARCHAR(45),
    modbus_slave_id INT,
    baud_rate INT,
    firmware_version VARCHAR(50),
    health_status VARCHAR(50) DEFAULT 'OK', -- Polled diagnostic flag
    is_deleted BOOLEAN DEFAULT FALSE, -- SOFT DELETE FLAG
    FOREIGN KEY (device_type_id) REFERENCES device_types(id),
    FOREIGN KEY (location_id) REFERENCES locations(id)
);

-- ==========================================
-- 4. INTERFACES & MODULES
-- ==========================================
CREATE TABLE device_interfaces (
    id INT AUTO_INCREMENT PRIMARY KEY,
    device_id INT NOT NULL,
    port_name VARCHAR(50) NOT NULL, -- e.g., 'L1', 'RS-485'
    interface_type VARCHAR(50), -- e.g., 'Analog', 'Digital'
    measurement_type VARCHAR(50), -- e.g., 'Voltage', 'Current'
    is_active BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE
);

CREATE TABLE device_modules (
    id INT AUTO_INCREMENT PRIMARY KEY,
    device_id INT NOT NULL,
    slot_number INT NOT NULL,
    module_type VARCHAR(100) NOT NULL, -- e.g., 'PAC 4DI/2DO'
    FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE
);