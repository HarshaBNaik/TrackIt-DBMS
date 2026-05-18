-- 1. vw_open_lost_items
CREATE OR REPLACE VIEW vw_open_lost_items AS
SELECT 
    i.item_id,
    i.title,
    i.description,
    i.date_lost_found,
    u.first_name AS reporter_first_name,
    u.last_name AS reporter_last_name,
    l.building_name,
    DATEDIFF(NOW(), i.created_at) AS days_since_reported
FROM items i
JOIN users u ON i.reporter_id = u.user_id
JOIN locations l ON i.location_id = l.location_id
WHERE i.report_type = 'lost' AND i.status = 'open';

-- 2. vw_open_found_items
CREATE OR REPLACE VIEW vw_open_found_items AS
SELECT 
    i.item_id,
    i.title,
    i.description,
    i.date_lost_found,
    u.first_name AS finder_first_name,
    u.last_name AS finder_last_name,
    l.building_name,
    i.is_handed_to_desk
FROM items i
JOIN users u ON i.reporter_id = u.user_id
JOIN locations l ON i.location_id = l.location_id
WHERE i.report_type = 'found' AND i.status = 'open';

-- 3. vw_pending_matches
CREATE OR REPLACE VIEW vw_pending_matches AS
SELECT 
    m.match_id,
    m.match_score,
    li.title AS lost_item_title,
    fi.title AS found_item_title,
    lu.first_name AS lost_reporter_first_name,
    lu.last_name AS lost_reporter_last_name,
    fu.first_name AS found_reporter_first_name,
    fu.last_name AS found_reporter_last_name
FROM matches m
JOIN items li ON m.lost_item_id = li.item_id
JOIN items fi ON m.found_item_id = fi.item_id
JOIN users lu ON li.reporter_id = lu.user_id
JOIN users fu ON fi.reporter_id = fu.user_id
WHERE m.match_status = 'pending';

-- 4. vw_monthly_summary
CREATE OR REPLACE VIEW vw_monthly_summary AS
SELECT 
    YEAR(created_at) AS year,
    MONTH(created_at) AS month,
    SUM(CASE WHEN report_type = 'lost' THEN 1 ELSE 0 END) AS total_lost,
    SUM(CASE WHEN report_type = 'found' THEN 1 ELSE 0 END) AS total_found,
    SUM(CASE WHEN status = 'returned' THEN 1 ELSE 0 END) AS total_returned,
    SUM(CASE WHEN status = 'donated' THEN 1 ELSE 0 END) AS total_donated
FROM items
GROUP BY YEAR(created_at), MONTH(created_at);

-- 5. vw_hotspot_locations
CREATE OR REPLACE VIEW vw_hotspot_locations AS
SELECT 
    i.location_id,
    l.building_name,
    COUNT(i.item_id) AS lost_items_count
FROM items i
JOIN locations l ON i.location_id = l.location_id
WHERE i.report_type = 'lost'
GROUP BY i.location_id, l.building_name
ORDER BY lost_items_count DESC;

-- 6. vw_category_stats
CREATE OR REPLACE VIEW vw_category_stats AS
SELECT 
    i.category_id,
    c.category_name,
    SUM(CASE WHEN i.report_type = 'lost' THEN 1 ELSE 0 END) AS count_lost,
    SUM(CASE WHEN i.report_type = 'found' THEN 1 ELSE 0 END) AS count_found,
    SUM(CASE WHEN i.status = 'returned' THEN 1 ELSE 0 END) AS count_returned
FROM items i
JOIN categories c ON i.category_id = c.category_id
GROUP BY i.category_id, c.category_name;

-- 7. vw_pending_claims
CREATE OR REPLACE VIEW vw_pending_claims AS
SELECT 
    c.claim_id,
    u.first_name AS claimer_first_name,
    u.last_name AS claimer_last_name,
    i.title AS item_title,
    c.claim_status,
    TIMESTAMPDIFF(HOUR, c.created_at, NOW()) AS hours_since_initiated
FROM claims c
JOIN users u ON c.claimer_id = u.user_id
JOIN items i ON c.item_id = i.item_id
WHERE c.claim_status IN ('otp_sent', 'pending', 'initiated');
