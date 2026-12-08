PRAGMA foreign_keys=ON;
CREATE TABLE customer_join (
 customer_row_id INTEGER PRIMARY KEY,
 CustomerHKey TEXT, CustomerH TEXT, CatH TEXT,
 TafzilS TEXT, CustomerS TEXT, CatS TEXT, MatchStatus TEXT,
 fuzzy_scanned_at TEXT
);
CREATE UNIQUE INDEX ux_customer_h ON customer_join(CustomerHKey) WHERE CustomerHKey IS NOT NULL;
CREATE UNIQUE INDEX ux_customer_s ON customer_join(TafzilS) WHERE TafzilS IS NOT NULL;
CREATE TABLE canonical_customer (
 canonical_customer_id INTEGER PRIMARY KEY,
 canonical_name TEXT, final_category TEXT,
 name_status TEXT NOT NULL DEFAULT 'Auto' CHECK(name_status IN ('Auto','Manual','NeedsReview')),
 category_status TEXT NOT NULL DEFAULT 'Auto' CHECK(category_status IN ('Auto','Manual','NeedsReview')),
 created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE customer_identity (
 customer_row_id INTEGER PRIMARY KEY REFERENCES customer_join(customer_row_id) ON DELETE RESTRICT,
 canonical_customer_id INTEGER NOT NULL REFERENCES canonical_customer(canonical_customer_id) ON DELETE RESTRICT,
 assigned_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_identity_canon ON customer_identity(canonical_customer_id);
CREATE TABLE match_decision (
 decision_id INTEGER PRIMARY KEY,
 source_row_id INTEGER NOT NULL REFERENCES customer_join(customer_row_id) ON DELETE RESTRICT,
 candidate_row_id INTEGER NOT NULL REFERENCES customer_join(customer_row_id) ON DELETE RESTRICT,
 fuzzy_score REAL NOT NULL CHECK(fuzzy_score BETWEEN 0 AND 100),
 decision TEXT NOT NULL DEFAULT 'Unresolved' CHECK(decision IN ('Unresolved','Approved','Rejected')),
 algorithm_version TEXT, selected_name TEXT, selected_category TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP, decided_at TEXT,
 CHECK(source_row_id < candidate_row_id),
 UNIQUE(source_row_id,candidate_row_id)
);
CREATE INDEX idx_decision_status_score ON match_decision(decision,fuzzy_score);
