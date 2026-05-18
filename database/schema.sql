-- 1. Create database
CREATE DATABASE IF NOT EXISTS trackitdb;
USE trackitdb;

-- 3. Create master tables first
CREATE TABLE categories (
    category_id INT AUTO_INCREMENT PRIMARY KEY COMMENT 'Unique identifier for the category',
    category_name ENUM('electronics', 'clothing', 'accessories', 'books', 'documents', 'keys', 'bags', 'other') NOT NULL COMMENT 'Category of the item using predefined ENUMs',
    description VARCHAR(255) COMMENT 'Detailed description of what falls under this category'
) COMMENT='Master table for item categories';

CREATE TABLE locations (
    location_id INT AUTO_INCREMENT PRIMARY KEY COMMENT 'Unique identifier for the location',
    building_name VARCHAR(100) NOT NULL COMMENT 'Name of the building on campus',
    room_number VARCHAR(50) COMMENT 'Specific room number or identifier',
    floor VARCHAR(50) COMMENT 'Floor level in the building'
) COMMENT='Master table for campus locations';

-- Other 3NF Tables
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY COMMENT 'Unique identifier for the user',
    role ENUM('student', 'desk_admin', 'super_admin') NOT NULL DEFAULT 'student' COMMENT 'Role of the user in the system',
    first_name VARCHAR(100) NOT NULL COMMENT 'First name of the user',
    last_name VARCHAR(100) NOT NULL COMMENT 'Last name of the user',
    email VARCHAR(255) NOT NULL UNIQUE COMMENT 'University email address of the user',
    password_hash VARCHAR(255) NOT NULL COMMENT 'Hashed password for authentication',
    phone_number VARCHAR(20) COMMENT 'Contact phone number',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Timestamp when user account was created',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Timestamp of last update to user record'
) COMMENT='Table storing all users: students and admins';

CREATE TABLE items (
    item_id INT AUTO_INCREMENT PRIMARY KEY COMMENT 'Unique identifier for the lost or found item',
    reporter_id INT NOT NULL COMMENT 'User who reported the item',
    category_id INT NOT NULL COMMENT 'Category of the item',
    location_id INT NOT NULL COMMENT 'Location where item was lost or found',
    title VARCHAR(255) NOT NULL COMMENT 'Short descriptive title of the item',
    description TEXT NOT NULL COMMENT 'Detailed description including identifying features',
    status ENUM('open', 'matched', 'claimed', 'returned', 'donated') NOT NULL DEFAULT 'open' COMMENT 'Current lifecycle status of the item',
    report_type ENUM('lost', 'found') NOT NULL COMMENT 'Whether this report is for a lost or found item',
    date_lost_found DATE NOT NULL COMMENT 'Date when the item was lost or found',
    time_lost_found TIME COMMENT 'Approximate time when the item was lost or found',
    image_path VARCHAR(255) COMMENT 'Path to the uploaded image of the item',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Timestamp when report was created',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Timestamp of last update to the report',
    FOREIGN KEY (reporter_id) REFERENCES users(user_id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (category_id) REFERENCES categories(category_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (location_id) REFERENCES locations(location_id) ON DELETE RESTRICT ON UPDATE CASCADE
) COMMENT='Table storing all reports of lost and found items';

CREATE TABLE matches (
    match_id INT AUTO_INCREMENT PRIMARY KEY COMMENT 'Unique identifier for a potential match',
    lost_item_id INT NOT NULL COMMENT 'Reference to the lost item report',
    found_item_id INT NOT NULL COMMENT 'Reference to the found item report',
    match_score DECIMAL(5,2) COMMENT 'Confidence score of the match from the fuzzy-matching engine',
    match_status ENUM('pending', 'approved', 'rejected') NOT NULL DEFAULT 'pending' COMMENT 'Status of the match review',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Timestamp when the match was generated',
    FOREIGN KEY (lost_item_id) REFERENCES items(item_id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (found_item_id) REFERENCES items(item_id) ON DELETE CASCADE ON UPDATE CASCADE
) COMMENT='Table linking potential matches between lost and found items';

CREATE TABLE claims (
    claim_id INT AUTO_INCREMENT PRIMARY KEY COMMENT 'Unique identifier for a claim',
    item_id INT NOT NULL COMMENT 'Reference to the found item being claimed',
    claimer_id INT NOT NULL COMMENT 'Reference to the user claiming the item',
    otp_code VARCHAR(10) NOT NULL COMMENT 'Generated OTP for claim verification',
    otp_expires_at TIMESTAMP NOT NULL COMMENT 'Expiration timestamp for the OTP',
    claim_status ENUM('initiated', 'verified', 'rejected', 'completed') NOT NULL DEFAULT 'initiated' COMMENT 'Current status of the claim process',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Timestamp when claim was initiated',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Timestamp of last update to the claim',
    FOREIGN KEY (item_id) REFERENCES items(item_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (claimer_id) REFERENCES users(user_id) ON DELETE RESTRICT ON UPDATE CASCADE
) COMMENT='Table managing the item claiming process and OTP verification';

CREATE TABLE audit_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY COMMENT 'Unique identifier for the audit log entry',
    user_id INT COMMENT 'Reference to the user who performed the action (NULL for system actions)',
    action_type ENUM('login', 'report_lost', 'report_found', 'match_created', 'claim_initiated', 'otp_verified', 'item_returned', 'item_donated') NOT NULL COMMENT 'Type of action performed',
    entity_id INT COMMENT 'ID of the affected record (item_id, claim_id, etc.)',
    entity_type VARCHAR(50) COMMENT 'Type of the affected record (items, claims, users, etc.)',
    details TEXT COMMENT 'Additional JSON or text details about the action',
    ip_address VARCHAR(45) COMMENT 'IP address from which the action was performed',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Timestamp when the action occurred',
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL ON UPDATE CASCADE
) COMMENT='Table storing an audit trail of all significant actions in the system';

-- 5. Add proper indexes on all foreign keys and frequently searched columns
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);

CREATE INDEX idx_items_reporter_id ON items(reporter_id);
CREATE INDEX idx_items_category_id ON items(category_id);
CREATE INDEX idx_items_location_id ON items(location_id);
CREATE INDEX idx_items_status ON items(status);
CREATE INDEX idx_items_report_type ON items(report_type);
CREATE INDEX idx_items_date ON items(date_lost_found);

CREATE INDEX idx_matches_lost_item ON matches(lost_item_id);
CREATE INDEX idx_matches_found_item ON matches(found_item_id);
CREATE INDEX idx_matches_status ON matches(match_status);

CREATE INDEX idx_claims_item_id ON claims(item_id);
CREATE INDEX idx_claims_claimer_id ON claims(claimer_id);
CREATE INDEX idx_claims_status ON claims(claim_status);

CREATE INDEX idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_action_type ON audit_logs(action_type);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at);

-- 1. Add column to users table
ALTER TABLE users ADD COLUMN roll_number VARCHAR(20) UNIQUE;
ALTER TABLE users ADD COLUMN is_active BOOLEAN DEFAULT TRUE;
ALTER TABLE users ADD COLUMN profile_photo_path VARCHAR(500);

-- 2. Add column to items table
ALTER TABLE items ADD COLUMN image_hash VARCHAR(64);
ALTER TABLE items ADD COLUMN additional_detail VARCHAR(255);
ALTER TABLE items ADD COLUMN is_handed_to_desk BOOLEAN DEFAULT FALSE;

-- 3. Add column to claims table
ALTER TABLE claims ADD COLUMN claim_reason TEXT;
ALTER TABLE claims ADD COLUMN handled_by INT;
ALTER TABLE claims ADD COLUMN completed_at TIMESTAMP NULL;
ALTER TABLE claims ADD COLUMN otp_attempts INT DEFAULT 0;

-- 4. Create notifications table
CREATE TABLE notifications (
    notif_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    message TEXT,
    notif_type ENUM('match_found','claim_update',
                    'otp_sent','item_returned','reminder'),
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    related_item_id INT,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (related_item_id) REFERENCES items(item_id)
);

-- 5. Create user_sessions table
CREATE TABLE user_sessions (
    session_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    session_token VARCHAR(255) UNIQUE NOT NULL,
    ip_address VARCHAR(45),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP,
    is_valid BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

-- 6. Add FULLTEXT index if not exists
ALTER TABLE items ADD FULLTEXT INDEX ft_items_description(title, description);

-- 7. Add FK for claims.handled_by
ALTER TABLE claims ADD CONSTRAINT fk_claims_handled_by 
FOREIGN KEY (handled_by) REFERENCES users(user_id);
