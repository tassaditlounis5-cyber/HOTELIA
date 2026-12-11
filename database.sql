CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'client' CHECK(role IN ('client','admin')));
CREATE TABLE IF NOT EXISTS hotels(id INTEGER PRIMARY KEY, name TEXT NOT NULL, city TEXT NOT NULL, description TEXT NOT NULL, theme TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)));
CREATE TABLE IF NOT EXISTS rooms(id INTEGER PRIMARY KEY, hotel_id INTEGER NOT NULL REFERENCES hotels(id), name TEXT NOT NULL, price INTEGER NOT NULL CHECK(price>0), capacity INTEGER NOT NULL CHECK(capacity>0), quantity INTEGER NOT NULL CHECK(quantity>0), amenities TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)));
CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), room_id INTEGER NOT NULL REFERENCES rooms(id), arrival TEXT NOT NULL, departure TEXT NOT NULL CHECK(departure>arrival), guests INTEGER NOT NULL CHECK(guests>0), total INTEGER NOT NULL CHECK(total>0), status TEXT NOT NULL DEFAULT 'confirmed' CHECK(status IN ('confirmed','cancelled')), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, csrf TEXT NOT NULL, user_id INTEGER REFERENCES users(id), expires TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_booking_dates ON bookings(room_id,status,arrival,departure);
INSERT OR IGNORE INTO hotels(id,name,city,description,theme) VALUES
(1,'Maison Azur','Alger','Une adresse fictive inspirée de la Méditerranée, pour un séjour élégant et lumineux.','coast'),
(2,'Dar Horizon','Oran','Un hôtel fictif contemporain au cœur de la ville, entre confort et découverte.','city'),
(3,'Sahara Évasion','Ghardaïa','Un refuge fictif aux couleurs du désert, pour un séjour dépaysant.','desert');
INSERT OR IGNORE INTO rooms(id,hotel_id,name,price,capacity,quantity,amenities) VALUES
(1,1,'Chambre Deluxe',12500,2,3,'Wi-Fi · Petit-déjeuner · Climatisation'),
(2,2,'Chambre Confort',8500,2,4,'Wi-Fi · Lit double · Climatisation'),
(3,3,'Suite Oasis',16000,4,2,'Wi-Fi · Terrasse · Petit-déjeuner'),
(4,1,'Suite Méditerranée',22000,4,2,'Vue mer · Salon · Petit-déjeuner'),
(5,2,'Chambre Solo',6500,1,3,'Wi-Fi · Bureau · Climatisation'),
(6,3,'Chambre Tradition',9500,2,3,'Wi-Fi · Patio · Climatisation');
