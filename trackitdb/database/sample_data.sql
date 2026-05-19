-- 1. Insert Categories (6 rows)
INSERT INTO categories (category_name, description) VALUES
('electronics', 'Phones, laptops, chargers, earphones'),
('clothing', 'Jackets, sweaters, caps'),
('accessories', 'Watches, sunglasses, rings'),
('books', 'Textbooks, notebooks, novels'),
('documents', 'ID cards, driving licenses, certificates'),
('keys', 'Room keys, bike keys');

-- 2. Insert Locations (8 rows)
INSERT INTO locations (building_name, room_number, floor) VALUES
('Main Block', 'Reception', 'Ground Floor'),
('Library', 'Reading Room A', 'First Floor'),
('Canteen', 'Main Hall', 'Ground Floor'),
('Lab Block', 'Computer Lab 3', 'Second Floor'),
('Hostel A', 'Common Room', 'Ground Floor'),
('Hostel B', 'Mess Area', 'Ground Floor'),
('Auditorium', 'Seat Row H', 'Ground Floor'),
('Sports Ground', 'Pavilion', 'Outdoors');

-- 3. Insert Users (5 rows)
INSERT INTO users (first_name, last_name, email, roll_number, password_hash, role, phone_number) VALUES
('Rahul', 'Sharma', 'rahul.s@university.edu', '19CSE045', 'hashed_password_placeholder', 'student', '9876543210'),
('Priya', 'Desai', 'priya.d@university.edu', '19ECE012', 'hashed_password_placeholder', 'student', '8765432109'),
('Amit', 'Verma', 'amit.admin@university.edu', 'ADM001', 'hashed_password_placeholder', 'desk_admin', '7654321098'),
('Rajesh', 'Kumar', 'rajesh.super@university.edu', 'SUP001', 'hashed_password_placeholder', 'super_admin', '6543210987'),
('Sneha', 'Patel', 'sneha.p@university.edu', '20ME034', 'hashed_password_placeholder', 'student', '5432109876');

-- 4. Insert Items (10 rows)
INSERT INTO items (reporter_id, category_id, location_id, title, description, status, report_type, date_lost_found) VALUES
(1, 1, 3, 'Black OnePlus 9 with cracked screen', 'Black OnePlus 9 phone with cracked screen protector', 'matched', 'lost', '2026-05-10'),
(5, 1, 3, 'Found OnePlus Phone', 'Black OnePlus 9 phone found near canteen', 'matched', 'found', '2026-05-10'),
(2, 3, 2, 'Blue Wildcraft bag', 'Blue backpack with a water bottle pocket', 'open', 'lost', '2026-05-12'),
(1, 3, 2, 'Found Blue Backpack', 'Wildcraft bag found on a reading desk', 'open', 'found', '2026-05-12'),
(2, 5, 5, 'Student ID card', 'My college ID card with lanyard', 'returned', 'lost', '2026-05-11'),
(5, 5, 5, 'Found ID Card', 'ID card belonging to Priya', 'returned', 'found', '2026-05-11'),
(5, 3, 8, 'Casio watch', 'Silver dial Titan watch with a brown strap', 'open', 'lost', '2026-05-16'),
(1, 2, 7, 'Puma Hoodie', 'Black puma hoodie size M', 'donated', 'found', '2026-04-05'),
(5, 3, 3, 'Water Bottle', 'Milton thermosteel 1L bottle', 'open', 'lost', '2026-05-16'),
(1, 1, 4, 'Boat Earbuds', 'Boat Airdopes 141 black case', 'open', 'found', '2026-05-18');

-- 5. Insert Matches (4 rows)
INSERT INTO matches (lost_item_id, found_item_id, match_score, match_status) VALUES
(1, 2, 95.50, 'approved'),
(3, 4, 88.00, 'pending'),
(5, 6, 100.00, 'approved'),
(7, 10, 45.00, 'rejected');

-- 6. Insert Claims (3 rows)
INSERT INTO claims (item_id, claimer_id, otp_code, otp_expires_at, claim_status, claim_reason) VALUES
(2, 1, '123456', DATE_ADD(NOW(), INTERVAL 10 MINUTE), 'initiated', 'This is exactly my phone'),
(4, 2, '654321', DATE_ADD(NOW(), INTERVAL 10 MINUTE), 'initiated', 'It is my bag'),
(6, 2, '111111', DATE_SUB(NOW(), INTERVAL 1 MINUTE), 'completed', 'Verified my keys');

-- 7. Insert Notifications (5 rows)
INSERT INTO notifications (user_id, title, message, notif_type, is_read, related_item_id) VALUES
(1, 'Match Found!', 'A match has been confirmed for your item.', 'match_found', FALSE, 1),
(2, 'Match Pending', 'A potential match was found.', 'match_found', TRUE, 3),
(2, 'Item Returned', 'Your item has been successfully returned.', 'item_returned', TRUE, 5),
(1, 'OTP Sent', 'An OTP has been sent for your claim.', 'otp_sent', FALSE, 2),
(3, 'Claim Update', 'A new claim has been initiated.', 'claim_update', FALSE, NULL);

-- 8. Insert Audit Logs (8 rows)
INSERT INTO audit_logs (user_id, action_type, entity_id, entity_type, details) VALUES
(1, 'report_lost', 1, 'items', 'Lost item reported: Black OnePlus 9'),
(5, 'report_found', 2, 'items', 'Found item reported: OnePlus Phone'),
(NULL, 'match_created', 1, 'matches', 'System generated match'),
(3, 'login', 3, 'users', 'Desk Admin logged in'),
(2, 'report_lost', 3, 'items', 'Lost item reported: Blue Wildcraft bag'),
(1, 'report_found', 4, 'items', 'Found item reported: Blue Backpack'),
(1, 'claim_initiated', 1, 'claims', 'Claim initiated for OnePlus 9'),
(3, 'item_returned', 3, 'claims', 'Item returned to claimant');
