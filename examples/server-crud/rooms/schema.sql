CREATE DATABASE IF NOT EXISTS rooms_demo;
USE rooms_demo;
CREATE TABLE IF NOT EXISTS rooms (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  capacity INT NOT NULL
);
-- Keep original examples, without overwriting existing IDs.
INSERT INTO rooms (id, name, capacity)
SELECT 1, 'Lab A', 30 WHERE NOT EXISTS (SELECT 1 FROM rooms WHERE id = 1);
INSERT INTO rooms (id, name, capacity)
SELECT 2, 'Room B', 50 WHERE NOT EXISTS (SELECT 1 FROM rooms WHERE id = 2);
INSERT INTO rooms (id, name, capacity)
SELECT 3, 'Lab C', 20 WHERE NOT EXISTS (SELECT 1 FROM rooms WHERE id = 3);
