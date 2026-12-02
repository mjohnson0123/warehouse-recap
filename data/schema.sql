-- Mock schema for the Warehouse Recap demo. Each table mirrors data a real system already holds.

-- Plan / reference
CREATE TABLE targets (key TEXT PRIMARY KEY, value REAL, note TEXT);
CREATE TABLE rate_card (service TEXT PRIMARY KEY, carrier TEXT, base REAL, per_lb REAL, zone_factor REAL, transit_days INT, tier TEXT);
CREATE TABLE carrier_allocations (carrier TEXT, daily_cap INT, start_date TEXT, end_date TEXT);   -- peak volume caps
CREATE TABLE forecast (date TEXT, hour INT, orders INT);                                         -- demand plan
CREATE TABLE labor_plan (date TEXT, function TEXT, planned_hrs REAL);

-- WMS
CREATE TABLE orders (order_id TEXT PRIMARY KEY, created_at TEXT, ship_by TEXT, zone TEXT, units INT, shipped_at TEXT, status TEXT);
CREATE TABLE waves (date TEXT, wave TEXT, release_time TEXT, orders INT);
CREATE TABLE pick_face_stockouts (date TEXT, hour INT, zone TEXT, sku TEXT, minutes_empty INT);
CREATE TABLE quality_events (date TEXT, zone TEXT, type TEXT, qty INT);                           -- short picks, mis-ships
CREATE TABLE asn_receipts (asn_id TEXT, po TEXT, vendor TEXT, scheduled_date TEXT, arrived_at TEXT, units INT,
                           dock_to_stock_hrs REAL, priority INT, backorders_waiting INT, appt_time TEXT, door INT);

-- Labor management
CREATE TABLE labor_hours (date TEXT, function TEXT, zone TEXT, planned_hrs REAL, actual_hrs REAL, units INT);

-- Multi-carrier parcel system
CREATE TABLE packages (pkg_id TEXT PRIMARY KEY, order_id TEXT, ship_date TEXT, prod_zone TEXT, carrier TEXT, service TEXT,
                       dest_zone INT, actual_wt REAL, carton TEXT, dim_wt REAL, billed_wt REAL, residential INT,
                       base_cost REAL, resi_fee REAL, peak_fee REAL, label_cost REAL,
                       alt_service TEXT, alt_cost REAL,                 -- cheapest service that still met the promise
                       label_created_at TEXT, first_scan_at TEXT);      -- NULL first scan = carrier never scanned it
CREATE TABLE carrier_pickups (date TEXT, carrier TEXT, pull INT, scheduled TEXT, arrived TEXT, status TEXT);

-- Carrier invoices
CREATE TABLE invoice_lines (invoice_id TEXT, carrier TEXT, invoice_date TEXT, pkg_id TEXT, charge_type TEXT, amount REAL, disputable INT);

-- Yard / dock / TMS
CREATE TABLE dock_appointments (id INTEGER PRIMARY KEY, date TEXT, direction TEXT, mode TEXT, carrier TEXT, destination TEXT,
                                scheduled TEXT, confirmed INT, minutes_late INT);

CREATE INDEX pk_date ON packages(ship_date);
CREATE INDEX ord_ship ON orders(shipped_at);
