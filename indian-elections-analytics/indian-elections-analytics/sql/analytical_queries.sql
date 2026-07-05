-- analytical_queries.sql
-- Sample analytical queries against the `indian_elections` MySQL database.
-- Demonstrates joins, aggregation, and window functions for a portfolio.

USE indian_elections;

-- 1. National seat tally per party per election year
SELECT
    e.year,
    p.party_name,
    p.alliance,
    COUNT(*) AS seats_won,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY e.year), 2) AS seat_share_pct
FROM candidates c
JOIN elections e ON c.election_id = e.election_id
JOIN parties p   ON c.party_id = p.party_id
WHERE c.is_winner = 1
GROUP BY e.year, p.party_name, p.alliance
ORDER BY e.year, seats_won DESC;


-- 2. State-wise dominant party per election (party with most seats in that state)
WITH state_party_seats AS (
    SELECT
        e.year, s.state_name, p.party_name,
        COUNT(*) AS seats,
        RANK() OVER (PARTITION BY e.year, s.state_name ORDER BY COUNT(*) DESC) AS rnk
    FROM candidates c
    JOIN elections e       ON c.election_id = e.election_id
    JOIN constituencies co ON c.constituency_id = co.constituency_id
    JOIN states s          ON co.state_id = s.state_id
    JOIN parties p         ON c.party_id = p.party_id
    WHERE c.is_winner = 1
    GROUP BY e.year, s.state_name, p.party_name
)
SELECT year, state_name, party_name AS leading_party, seats
FROM state_party_seats
WHERE rnk = 1
ORDER BY year, state_name;


-- 3. Closest 10 contests (by winning margin %) in the most recent election
SELECT
    co.constituency_name, s.state_name,
    w.candidate_name AS winner, wp.party_name AS winner_party, w.vote_share_pct AS winner_share,
    r.candidate_name AS runner_up, rp.party_name AS runner_up_party, r.vote_share_pct AS runner_up_share,
    ROUND(w.vote_share_pct - r.vote_share_pct, 2) AS margin_pct
FROM candidates w
JOIN constituencies co ON w.constituency_id = co.constituency_id
JOIN states s ON co.state_id = s.state_id
JOIN parties wp ON w.party_id = wp.party_id
JOIN elections e ON w.election_id = e.election_id
JOIN candidates r
    ON r.election_id = w.election_id AND r.constituency_id = w.constituency_id
JOIN parties rp ON r.party_id = rp.party_id
WHERE w.is_winner = 1
  AND r.candidate_id = (
      SELECT c2.candidate_id FROM candidates c2
      WHERE c2.election_id = w.election_id AND c2.constituency_id = w.constituency_id
        AND c2.is_winner = 0
      ORDER BY c2.votes_secured DESC LIMIT 1
  )
  AND e.year = (SELECT MAX(year) FROM elections)
ORDER BY margin_pct ASC
LIMIT 10;


-- 4. National average voter turnout trend across all election years
SELECT e.year, ROUND(AVG(t.turnout_pct), 2) AS national_avg_turnout_pct
FROM turnout t
JOIN elections e ON t.election_id = e.election_id
GROUP BY e.year
ORDER BY e.year;


-- 5. Gender representation among winners, per election year
SELECT
    e.year, c.gender,
    COUNT(*) AS winners,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY e.year), 2) AS pct_of_winners
FROM candidates c
JOIN elections e ON c.election_id = e.election_id
WHERE c.is_winner = 1
GROUP BY e.year, c.gender
ORDER BY e.year, c.gender;


-- 6. Reserved-category (SC/ST) seat outcomes: which parties win them most
SELECT
    co.reserved_category, p.party_name, COUNT(*) AS seats_won
FROM candidates c
JOIN constituencies co ON c.constituency_id = co.constituency_id
JOIN parties p ON c.party_id = p.party_id
JOIN elections e ON c.election_id = e.election_id
WHERE c.is_winner = 1 AND co.reserved_category IN ('SC', 'ST')
  AND e.year = (SELECT MAX(year) FROM elections)
GROUP BY co.reserved_category, p.party_name
ORDER BY co.reserved_category, seats_won DESC;


-- 7. Incumbency-style check: parties that won the same constituency in
--    consecutive elections (2019 -> 2024)
SELECT
    co.constituency_name, s.state_name, p19.party_name AS winner_2019, p24.party_name AS winner_2024,
    (p19.party_id = p24.party_id) AS retained_seat
FROM candidates c19
JOIN elections e19 ON c19.election_id = e19.election_id AND e19.year = 2019
JOIN candidates c24
    ON c19.constituency_id = c24.constituency_id
JOIN elections e24 ON c24.election_id = e24.election_id AND e24.year = 2024
JOIN constituencies co ON c19.constituency_id = co.constituency_id
JOIN states s ON co.state_id = s.state_id
JOIN parties p19 ON c19.party_id = p19.party_id
JOIN parties p24 ON c24.party_id = p24.party_id
WHERE c19.is_winner = 1 AND c24.is_winner = 1
ORDER BY retained_seat, s.state_name;
