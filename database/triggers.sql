DELIMITER //

-- TRIGGER 1: after_item_insert
CREATE TRIGGER after_item_insert
AFTER INSERT ON items
FOR EACH ROW
BEGIN
    IF NEW.report_type = 'lost' THEN
        INSERT INTO audit_logs (user_id, action_type, entity_id, entity_type)
        VALUES (NEW.reporter_id, 'report_lost', NEW.item_id, 'items');
    ELSEIF NEW.report_type = 'found' THEN
        INSERT INTO audit_logs (user_id, action_type, entity_id, entity_type)
        VALUES (NEW.reporter_id, 'report_found', NEW.item_id, 'items');
    END IF;
END //

-- TRIGGER 2: after_match_confirmed
CREATE TRIGGER after_match_confirmed
AFTER UPDATE ON matches
FOR EACH ROW
BEGIN
    DECLARE v_owner_id INT;
    IF NEW.match_status = 'confirmed' AND OLD.match_status != 'confirmed' THEN
        UPDATE items SET status = 'matched' 
        WHERE item_id IN (NEW.lost_item_id, NEW.found_item_id);
        
        SELECT reporter_id INTO v_owner_id FROM items WHERE item_id = NEW.lost_item_id LIMIT 1;
        
        INSERT INTO notifications (user_id, title, message, notif_type, related_item_id)
        VALUES (v_owner_id, 'Match Found for your item!', 'A match was confirmed for your lost item.', 'match_found', NEW.lost_item_id);
    END IF;
END //

-- TRIGGER 3: after_claim_completed
CREATE TRIGGER after_claim_completed
AFTER UPDATE ON claims
FOR EACH ROW
BEGIN
    DECLARE v_lost_id INT;
    IF NEW.claim_status = 'completed' AND OLD.claim_status != 'completed' THEN
        SELECT lost_item_id INTO v_lost_id FROM matches WHERE found_item_id = NEW.item_id AND match_status = 'confirmed' LIMIT 1;
        
        UPDATE items SET status = 'returned' 
        WHERE item_id IN (NEW.item_id, v_lost_id);
        
        INSERT INTO audit_logs (user_id, action_type, entity_id, entity_type)
        VALUES (NEW.handled_by, 'item_returned', NEW.item_id, 'items');
    END IF;
END //

-- TRIGGER 4: before_otp_generated
CREATE TRIGGER before_otp_generated
BEFORE UPDATE ON claims
FOR EACH ROW
BEGIN
    IF NEW.claim_status = 'otp_sent' AND OLD.claim_status != 'otp_sent' THEN
        SET NEW.otp_expires_at = DATE_ADD(NOW(), INTERVAL 10 MINUTE);
    END IF;
END //

DELIMITER ;

-- Enable event scheduler
SET GLOBAL event_scheduler = ON;

-- EVENT: evt_cleanup_expired_otps
CREATE EVENT evt_cleanup_expired_otps
ON SCHEDULE EVERY 15 MINUTE
DO
    UPDATE claims SET otp_code = NULL 
    WHERE otp_expires_at < NOW() 
    AND claim_status = 'otp_sent';

-- EVENT: evt_flag_old_items
CREATE EVENT evt_flag_old_items
ON SCHEDULE EVERY 1 DAY
DO
    UPDATE items SET status = 'donated'
    WHERE status = 'open'
    AND created_at < DATE_SUB(NOW(), INTERVAL 30 DAY);
