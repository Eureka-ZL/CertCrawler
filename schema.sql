-- Database Schema for Certification Risk Monitoring System

-- Users & Roles (RBAC)
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) CHECK (role IN ('admin', 'user')) DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 1. News & Certification Updates (SGS, UL, NTEK)
CREATE TABLE news_updates (
    id SERIAL PRIMARY KEY,
    source_agency VARCHAR(50) NOT NULL, -- SGS, UL, NTEK
    title VARCHAR(500) NOT NULL,
    content TEXT,
    summary TEXT,
    publish_date DATE,
    source_url VARCHAR(1000) UNIQUE NOT NULL, -- Deduplication key
    crawled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    risk_level VARCHAR(20), -- Low, Medium, High (AI Assessed)
    analyzed_at TIMESTAMP, -- Last AI analysis time
    risk_updated_at TIMESTAMP -- Last risk-level change time (AI or manual)
);

-- 2. Medical Device Registrations (US, CN, EU, JP, KR, TW)
CREATE TABLE medical_registrations (
    id SERIAL PRIMARY KEY,
    region VARCHAR(10) NOT NULL, -- US, CN, EU, JP, KR, TW
    product_name VARCHAR(500),
    applicant_name VARCHAR(500),
    registration_number VARCHAR(100), -- Unique identifier per region usually
    
    -- Specific Requirement: Device Grade
    device_grade VARCHAR(50), -- Class I, II, III etc.
    
    submission_date DATE,
    approval_date DATE,
    status VARCHAR(50),      -- Active, Expired
    source_url VARCHAR(1000),
    crawled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(region, registration_number)
);

-- 3. Adverse Events & Recalls (MAUDE, EUDAMED, etc.)
CREATE TABLE medical_recalls (
    id SERIAL PRIMARY KEY,
    region VARCHAR(10) NOT NULL,
    event_type VARCHAR(50), -- Recall, Adverse Event, Safety Alert
    product_name VARCHAR(500),
    manufacturer VARCHAR(500),
    
    -- Specific Requirement: Cause
    cause TEXT, -- Description of the defect or adverse event cause
    risk_description TEXT,
    
    event_date DATE,
    report_date DATE,
    source_url VARCHAR(1000) UNIQUE,
    crawled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. Customs & Rulings (US, EU, KR, TW)
CREATE TABLE customs_rulings (
    id SERIAL PRIMARY KEY,
    region VARCHAR(10) NOT NULL,
    case_number VARCHAR(100),
    
    -- Specific Requirements: Ruling Info
    goods_description TEXT,
    ruling_description TEXT,
    hs_code VARCHAR(50),
    
    ruling_date DATE,
    source_url VARCHAR(1000) UNIQUE,
    crawled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 5. Guidance & Regulations
CREATE TABLE guidance_docs (
    id SERIAL PRIMARY KEY,
    region VARCHAR(10) NOT NULL,
    title VARCHAR(500),
    doc_number VARCHAR(100),
    summary TEXT,
    publish_date DATE,
    source_url VARCHAR(1000) UNIQUE,
    crawled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for frequent searches
CREATE INDEX idx_news_date ON news_updates(publish_date);
CREATE INDEX idx_regs_region ON medical_registrations(region);
CREATE INDEX idx_recalls_type ON medical_recalls(event_type);
