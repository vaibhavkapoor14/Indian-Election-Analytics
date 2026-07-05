-- schema.sql
-- MySQL schema for the Indian Elections Analytics project.
-- Run this before scripts/load_mysql.py, or let the load script create the
-- database itself (it runs this file automatically).

CREATE DATABASE IF NOT EXISTS indian_elections
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE indian_elections;

DROP TABLE IF EXISTS candidates;
DROP TABLE IF EXISTS turnout;
DROP TABLE IF EXISTS constituencies;
DROP TABLE IF EXISTS parties;
DROP TABLE IF EXISTS elections;
DROP TABLE IF EXISTS states;

CREATE TABLE states (
  state_id   INT PRIMARY KEY,
  state_name VARCHAR(100) NOT NULL,
  region     VARCHAR(20)  NOT NULL,
  seats      INT NOT NULL
) ENGINE=InnoDB;

CREATE TABLE elections (
  election_id    INT PRIMARY KEY,
  year           INT NOT NULL,
  election_name  VARCHAR(50) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE parties (
  party_id      INT PRIMARY KEY,
  party_name    VARCHAR(100) NOT NULL,
  alliance      VARCHAR(100),
  ideology_tag  VARCHAR(50)
) ENGINE=InnoDB;

CREATE TABLE constituencies (
  constituency_id     INT PRIMARY KEY,
  constituency_name   VARCHAR(100) NOT NULL,
  state_id            INT NOT NULL,
  reserved_category   VARCHAR(10) NOT NULL,
  area_type           VARCHAR(20) NOT NULL,
  FOREIGN KEY (state_id) REFERENCES states(state_id)
) ENGINE=InnoDB;

CREATE TABLE turnout (
  election_id     INT NOT NULL,
  constituency_id INT NOT NULL,
  electors        BIGINT NOT NULL,
  votes_polled    BIGINT NOT NULL,
  turnout_pct     DECIMAL(5,2) NOT NULL,
  PRIMARY KEY (election_id, constituency_id),
  FOREIGN KEY (election_id) REFERENCES elections(election_id),
  FOREIGN KEY (constituency_id) REFERENCES constituencies(constituency_id)
) ENGINE=InnoDB;

CREATE TABLE candidates (
  candidate_id     INT PRIMARY KEY,
  election_id      INT NOT NULL,
  constituency_id  INT NOT NULL,
  party_id         INT NOT NULL,
  candidate_name   VARCHAR(100) NOT NULL,
  gender           CHAR(1) NOT NULL,
  age              INT NOT NULL,
  votes_secured    BIGINT NOT NULL,
  vote_share_pct   DECIMAL(5,2) NOT NULL,
  is_winner        TINYINT(1) NOT NULL DEFAULT 0,
  FOREIGN KEY (election_id) REFERENCES elections(election_id),
  FOREIGN KEY (constituency_id) REFERENCES constituencies(constituency_id),
  FOREIGN KEY (party_id) REFERENCES parties(party_id),
  INDEX idx_candidates_election (election_id),
  INDEX idx_candidates_constituency (constituency_id),
  INDEX idx_candidates_party (party_id),
  INDEX idx_candidates_winner (is_winner)
) ENGINE=InnoDB;
