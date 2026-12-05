-- 1. Create and select the project database
CREATE DATABASE IF NOT EXISTS it_helpdesk_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE it_helpdesk_db;

-- 2. Users Table (Customer, agent and admin information)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    department VARCHAR(100) DEFAULT 'General',
    role ENUM('customer', 'agent', 'admin') NOT NULL DEFAULT 'customer',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 3. Categories Table (Network, Hardware, Software, etc.)
CREATE TABLE IF NOT EXISTS categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(255) DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Seed standard IT Helpdesk categories
INSERT IGNORE INTO categories (name, description) VALUES
('Network', 'Wi-Fi, VPN, internet connectivity, and firewall issues'),
('Hardware', 'Laptops, desktops, monitors, printers, and peripherals'),
('Software', 'OS errors, application installations, and bug reports'),
('Account & Access', 'Password resets, permissions, SSO, and account lockouts'),
('Email & Communication', 'Outlook, Teams, Slack, and email delivery issues');

-- 4. SLA Policies Table (SLA targets for different priorities)
CREATE TABLE IF NOT EXISTS sla_policies (
    id INT AUTO_INCREMENT PRIMARY KEY,
    priority ENUM('Low', 'Medium', 'High', 'Critical') NOT NULL UNIQUE,
    response_time_hours INT NOT NULL,
    resolution_time_hours INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Seed default SLA targets per priority
INSERT IGNORE INTO sla_policies (priority, response_time_hours, resolution_time_hours) VALUES
('Low', 24, 72),
('Medium', 8, 24),
('High', 2, 8),
('Critical', 1, 4);

-- 5. Tickets Table (IT support tickets + ML predictions + SLA pause tracking)
CREATE TABLE IF NOT EXISTS tickets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    category_id INT DEFAULT NULL,
    priority ENUM('Low', 'Medium', 'High', 'Critical') NOT NULL DEFAULT 'Medium',
    status ENUM('Open', 'In Progress', 'On Hold', 'Resolved', 'Closed') NOT NULL DEFAULT 'Open',
    
    -- ML Predictions (Weeks 9, 10, 11)
    predicted_category_id INT DEFAULT NULL,
    estimated_resolution_hours FLOAT DEFAULT NULL,
    
    -- SLA Tracking & Pauses (Weeks 12 & 14)
    sla_policy_id INT DEFAULT NULL,
    sla_due_at TIMESTAMP NULL DEFAULT NULL,
    paused_at TIMESTAMP NULL DEFAULT NULL,
    total_paused_seconds INT NOT NULL DEFAULT 0,
    sla_breached BOOLEAN NOT NULL DEFAULT FALSE,
    
    -- Ownership & Timestamps
    created_by INT NOT NULL,
    assigned_to INT DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP NULL DEFAULT NULL,
    
    CONSTRAINT fk_ticket_category FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL,
    CONSTRAINT fk_ticket_pred_category FOREIGN KEY (predicted_category_id) REFERENCES categories(id) ON DELETE SET NULL,
    CONSTRAINT fk_ticket_sla FOREIGN KEY (sla_policy_id) REFERENCES sla_policies(id) ON DELETE SET NULL,
    CONSTRAINT fk_ticket_creator FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_ticket_assignee FOREIGN KEY (assigned_to) REFERENCES users(id) ON DELETE SET NULL
);

-- 6. Comments Table (Communication on tickets)
CREATE TABLE IF NOT EXISTS comments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    ticket_id INT NOT NULL,
    user_id INT NOT NULL,
    comment TEXT NOT NULL,
    is_internal BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_comment_ticket FOREIGN KEY (ticket_id) REFERENCES tickets(id) ON DELETE CASCADE,
    CONSTRAINT fk_comment_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 7. Audit Logs Table (Record of ticket changes)
CREATE TABLE IF NOT EXISTS audit_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    ticket_id INT NOT NULL,
    changed_by INT NOT NULL,
    action VARCHAR(100) NOT NULL,
    old_value VARCHAR(100) DEFAULT NULL,
    new_value VARCHAR(100) DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_audit_ticket FOREIGN KEY (ticket_id) REFERENCES tickets(id) ON DELETE CASCADE,
    CONSTRAINT fk_audit_user FOREIGN KEY (changed_by) REFERENCES users(id) ON DELETE CASCADE
);
