DELIMITER //

-- 1. sp_register_user
CREATE PROCEDURE sp_register_user(
    IN p_first_name VARCHAR(100),
    IN p_last_name VARCHAR(100),
    IN p_email VARCHAR(255),
    IN p_roll_number VARCHAR(20),
    IN p_password_hash VARCHAR(255),
    IN p_phone VARCHAR(20)
)
BEGIN
    DECLARE email_exists INT;
    DECLARE roll_exists INT;
    
    SELECT COUNT(*) INTO email_exists FROM users WHERE email = p_email;
    IF email_exists > 0 THEN
        SELECT 'Error: Email already exists' AS result;
    ELSE
        SELECT COUNT(*) INTO roll_exists FROM users WHERE roll_number = p_roll_number;
        IF roll_exists > 0 THEN
            SELECT 'Error: Roll number already exists' AS result;
        ELSE
            INSERT INTO users (first_name, last_name, email, roll_number, password_hash, phone_number)
            VALUES (p_first_name, p_last_name, p_email, p_roll_number, p_password_hash, p_phone);
            SELECT 'SUCCESS' AS result;
        END IF;
    END IF;
END //

-- 2. sp_report_item
CREATE PROCEDURE sp_report_item(
   IN p_reporter_id INT,
   IN p_category_id INT,
   IN p_location_id INT,
   IN p_title VARCHAR(255),
   IN p_description TEXT,
   IN p_report_type ENUM('lost', 'found'),
   IN p_date_lost_found DATE,
   IN p_image_path VARCHAR(255),
   IN p_image_hash VARCHAR(64)
)
BEGIN
    DECLARE v_new_item_id INT;

    INSERT INTO items (reporter_id, category_id, location_id, title, description, report_type, date_lost_found, image_path, image_hash)
    VALUES (p_reporter_id, p_category_id, p_location_id, p_title, p_description, p_report_type, p_date_lost_found, p_image_path, p_image_hash);
    
    SET v_new_item_id = LAST_INSERT_ID();
    
    CALL sp_run_matching(v_new_item_id, p_report_type);
    
    SELECT v_new_item_id AS item_id;
END //

-- 3. sp_run_matching
CREATE PROCEDURE sp_run_matching(
    IN p_item_id INT,
    IN p_report_type ENUM('lost', 'found')
)
BEGIN
    DECLARE v_category_id INT;
    DECLARE v_location_id INT;
    DECLARE v_description TEXT;
    DECLARE v_title VARCHAR(255);
    DECLARE v_match_count INT DEFAULT 0;

    SELECT category_id, location_id, description, title 
    INTO v_category_id, v_location_id, v_description, v_title
    FROM items WHERE item_id = p_item_id;

    IF p_report_type = 'lost' THEN
        INSERT INTO matches (lost_item_id, found_item_id, match_score, match_status)
        SELECT 
            p_item_id,
            item_id,
            (40 + (MATCH(title, description) AGAINST (v_description IN BOOLEAN MODE)) * 40 + IF(location_id = v_location_id, 20, 0)) AS total_score,
            'pending'
        FROM items
        WHERE report_type = 'found' AND status = 'open' AND category_id = v_category_id
        HAVING total_score >= 50;
        
        SET v_match_count = ROW_COUNT();
    ELSE
        INSERT INTO matches (lost_item_id, found_item_id, match_score, match_status)
        SELECT 
            item_id,
            p_item_id,
            (40 + (MATCH(title, description) AGAINST (v_description IN BOOLEAN MODE)) * 40 + IF(location_id = v_location_id, 20, 0)) AS total_score,
            'pending'
        FROM items
        WHERE report_type = 'lost' AND status = 'open' AND category_id = v_category_id
        HAVING total_score >= 50;
        
        SET v_match_count = ROW_COUNT();
    END IF;

    SELECT v_match_count AS match_count;
END //

-- 4. sp_initiate_claim
CREATE PROCEDURE sp_initiate_claim(
    IN p_item_id INT,
    IN p_claimer_id INT,
    IN p_claim_reason TEXT
)
BEGIN
    DECLARE v_status ENUM('open', 'matched', 'claimed', 'returned', 'donated');
    DECLARE v_reporter_id INT;
    DECLARE v_otp_code VARCHAR(6);
    DECLARE v_claim_id INT;

    SELECT status, reporter_id INTO v_status, v_reporter_id 
    FROM items WHERE item_id = p_item_id;

    IF v_status = 'matched' THEN
        SET v_otp_code = LPAD(FLOOR(RAND() * 999999), 6, '0');
        
        INSERT INTO claims (item_id, claimer_id, claim_status, claim_reason, otp_code, otp_expires_at)
        VALUES (p_item_id, p_claimer_id, 'otp_sent', p_claim_reason, v_otp_code, DATE_ADD(NOW(), INTERVAL 10 MINUTE));
        
        SET v_claim_id = LAST_INSERT_ID();
        
        INSERT INTO notifications (user_id, title, message, notif_type, related_item_id)
        VALUES (v_reporter_id, 'Someone claimed your item', 'Someone claimed your item', 'claim_update', p_item_id);
        
        SELECT v_claim_id AS claim_id, v_otp_code AS otp_code;
    ELSE
        SELECT 'Error: Item is not in matched status' AS result;
    END IF;
END //

-- 5. sp_verify_otp
CREATE PROCEDURE sp_verify_otp(
    IN p_claim_id INT,
    IN p_entered_otp VARCHAR(10),
    IN p_admin_id INT
)
BEGIN
    DECLARE v_attempts INT;
    DECLARE v_expires_at TIMESTAMP;
    DECLARE v_real_otp VARCHAR(10);
    
    SELECT otp_attempts, otp_expires_at, otp_code 
    INTO v_attempts, v_expires_at, v_real_otp
    FROM claims WHERE claim_id = p_claim_id;
    
    IF v_attempts >= 3 THEN
        SELECT 'MAX_ATTEMPTS' AS result;
    ELSEIF v_expires_at < NOW() THEN
        SELECT 'EXPIRED' AS result;
    ELSEIF v_real_otp != p_entered_otp THEN
        UPDATE claims SET otp_attempts = otp_attempts + 1 WHERE claim_id = p_claim_id;
        SELECT 'INVALID' AS result;
    ELSE
        UPDATE claims SET claim_status = 'verified' WHERE claim_id = p_claim_id;
        SELECT 'SUCCESS' AS result;
    END IF;
END //

-- 6. sp_complete_handover
CREATE PROCEDURE sp_complete_handover(
    IN p_claim_id INT,
    IN p_admin_id INT
)
BEGIN
    UPDATE claims 
    SET claim_status = 'completed', 
        handled_by = p_admin_id, 
        completed_at = NOW()
    WHERE claim_id = p_claim_id;
    
    SELECT 'SUCCESS' AS result;
END //

DELIMITER ;
