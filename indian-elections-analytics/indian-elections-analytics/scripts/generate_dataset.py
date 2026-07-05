"""
generate_dataset.py

Generates a synthetic-but-realistic Indian general election (Lok Sabha style)
dataset for a Python/pandas + MySQL + Power BI + Tableau analytics project.

IMPORTANT: This is a SYNTHETIC dataset for learning/portfolio purposes.
Real Indian state names and constituency-style naming are used for realism,
but PARTY NAMES, CANDIDATES, and ALL RESULTS ARE FICTIONAL and randomly
generated. This is not official Election Commission of India (ECI) data and
must not be used to make claims about real election outcomes.

Generates, across 4 election cycles (2009, 2014, 2019, 2024):
  - states.csv         : 28 states + 8 union territories
  - constituencies.csv : ~543 Lok-Sabha-style constituencies
  - parties.csv        : 12 fictional national/regional parties
  - elections.csv      : the 4 election cycles
  - candidates.csv     : ~4-8 candidates per constituency per election
  - turnout.csv         : elector/voter turnout per constituency per election

Usage:
    python3 generate_dataset.py --outdir ../data/raw --seed 7
"""
import argparse
import csv
import os
import random

STATES = [
    ("Andhra Pradesh", "South", 25), ("Arunachal Pradesh", "Northeast", 2),
    ("Assam", "Northeast", 14), ("Bihar", "East", 40), ("Chhattisgarh", "Central", 11),
    ("Goa", "West", 2), ("Gujarat", "West", 26), ("Haryana", "North", 10),
    ("Himachal Pradesh", "North", 4), ("Jharkhand", "East", 14),
    ("Karnataka", "South", 28), ("Kerala", "South", 20), ("Madhya Pradesh", "Central", 29),
    ("Maharashtra", "West", 48), ("Manipur", "Northeast", 2), ("Meghalaya", "Northeast", 2),
    ("Mizoram", "Northeast", 1), ("Nagaland", "Northeast", 1), ("Odisha", "East", 21),
    ("Punjab", "North", 13), ("Rajasthan", "North", 25), ("Sikkim", "Northeast", 1),
    ("Tamil Nadu", "South", 39), ("Telangana", "South", 17), ("Tripura", "Northeast", 2),
    ("Uttar Pradesh", "North", 80), ("Uttarakhand", "North", 5), ("West Bengal", "East", 42),
    ("Andaman and Nicobar Islands", "UT", 1), ("Chandigarh", "UT", 1),
    ("Dadra and Nagar Haveli and Daman and Diu", "UT", 2), ("Delhi", "UT", 7),
    ("Jammu and Kashmir", "UT", 5), ("Ladakh", "UT", 1), ("Lakshadweep", "UT", 1),
    ("Puducherry", "UT", 1),
]

# Fictional parties (deliberately NOT real party names/abbreviations)
PARTIES = [
    ("National Progress Congress", "National Unity Front", "Centrist"),
    ("Bharat Development Alliance", "National Unity Front", "Center-right"),
    ("People's Justice Party", "Progressive Coalition", "Center-left"),
    ("Samyukta Kisan Morcha", "Progressive Coalition", "Agrarian"),
    ("Rashtriya Samaj Dal", "Regional Bloc", "Regional"),
    ("Loktantrik Ekta Party", "Regional Bloc", "Regional"),
    ("Swaraj Nirman Party", "Independent Bloc", "Populist"),
    ("Communist Workers Front", "Left Alliance", "Left"),
    ("Bahujan Mukti Morcha", "Social Justice Front", "Social Justice"),
    ("Green Bharat Party", "Independent Bloc", "Environmentalist"),
    ("Rashtriya Vikas Dal", "National Unity Front", "Nationalist"),
    ("Independent", "None", "N/A"),
]

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Krishna",
    "Ishaan", "Rohan", "Priya", "Ananya", "Diya", "Saanvi", "Aadhya", "Kavya",
    "Meera", "Neha", "Pooja", "Riya", "Suresh", "Ramesh", "Mahesh", "Rajesh",
    "Sunita", "Kavita", "Lakshmi", "Radha", "Anil", "Sanjay", "Deepak", "Vikram",
    "Farhan", "Imran", "Zoya", "Ayesha", "Manpreet", "Gurpreet", "Harpreet",
    "Thomas", "George", "Mary", "Elizabeth",
]

LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Reddy", "Nair", "Iyer", "Singh", "Kumar",
    "Gupta", "Das", "Mukherjee", "Chatterjee", "Rao", "Naidu", "Pillai",
    "Menon", "Joshi", "Desai", "Kulkarni", "Shah", "Yadav", "Chauhan",
    "Choudhary", "Bhatt", "Malhotra", "Kapoor", "Khan", "Ansari", "Sheikh",
    "Fernandes", "D'Souza", "Thomas", "Lyngdoh", "Marak", "Ao", "Sangma",
]

ELECTIONS = [
    (1, 2009, "General Election 2009"),
    (2, 2014, "General Election 2014"),
    (3, 2019, "General Election 2019"),
    (4, 2024, "General Election 2024"),
]


def gen_states():
    rows = []
    for i, (name, region, seats) in enumerate(STATES, start=1):
        rows.append({"state_id": i, "state_name": name, "region": region, "seats": seats})
    return rows


def gen_constituencies(rng, states):
    rows = []
    cid = 1
    for state in states:
        for n in range(1, state["seats"] + 1):
            reserved = rng.choices(["General", "SC", "ST"], weights=[75, 15, 10])[0]
            area_type = rng.choices(["Urban", "Rural", "Semi-Urban"], weights=[30, 45, 25])[0]
            rows.append({
                "constituency_id": cid,
                "constituency_name": f"{state['state_name']} - {n:02d}",
                "state_id": state["state_id"],
                "reserved_category": reserved,
                "area_type": area_type,
            })
            cid += 1
    return rows


def gen_parties():
    rows = []
    for i, (name, alliance, ideology) in enumerate(PARTIES, start=1):
        rows.append({"party_id": i, "party_name": name, "alliance": alliance, "ideology_tag": ideology})
    return rows


def gen_elections():
    return [{"election_id": e, "year": y, "election_name": n} for e, y, n in ELECTIONS]


def gen_candidates_and_turnout(rng, elections, constituencies, parties):
    candidates = []
    turnout = []
    candidate_id = 1

    # give a few parties a slowly shifting national tailwind across elections,
    # purely to make trend charts interesting -- fictional, not modeled on reality
    party_ids = [p["party_id"] for p in parties if p["party_name"] != "Independent"]
    momentum = {pid: rng.uniform(0.7, 1.3) for pid in party_ids}

    for election in elections:
        # drift momentum a bit each cycle
        for pid in momentum:
            momentum[pid] *= rng.uniform(0.85, 1.2)

        for c in constituencies:
            n_candidates = rng.randint(4, 8)
            chosen_parties = rng.sample(party_ids, k=min(n_candidates - 1, len(party_ids)))
            chosen_parties.append(rng.choice(party_ids))  # allow duplicates rarely (independent-heavy seats)
            # add one guaranteed "Independent" slot sometimes
            if rng.random() < 0.4:
                chosen_parties[-1] = 12  # Independent party_id

            electors = rng.randint(1_200_000, 2_200_000)
            turnout_pct = round(rng.uniform(55.0, 78.0), 1)
            votes_polled = int(electors * turnout_pct / 100)

            weights = []
            for pid in chosen_parties:
                base = momentum.get(pid, 0.5) if pid != 12 else 0.4
                weights.append(max(0.05, base * rng.uniform(0.6, 1.4)))
            total_w = sum(weights)
            shares = [w / total_w for w in weights]

            votes_list = [int(votes_polled * s) for s in shares]
            # assign remaining votes (NOTA / rounding) to keep totals sane
            diff = votes_polled - sum(votes_list)
            votes_list[0] += max(diff, 0)

            results = list(zip(chosen_parties, votes_list))
            results.sort(key=lambda x: -x[1])
            winner_party = results[0][0]

            for rank, (pid, votes) in enumerate(results):
                name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
                gender = rng.choices(["M", "F"], weights=[78, 22])[0]
                age = rng.randint(28, 72)
                vote_share = round(100.0 * votes / votes_polled, 2) if votes_polled else 0.0
                candidates.append({
                    "candidate_id": candidate_id,
                    "election_id": election["election_id"],
                    "constituency_id": c["constituency_id"],
                    "party_id": pid,
                    "candidate_name": name,
                    "gender": gender,
                    "age": age,
                    "votes_secured": votes,
                    "vote_share_pct": vote_share,
                    "is_winner": 1 if rank == 0 else 0,
                })
                candidate_id += 1

            turnout.append({
                "election_id": election["election_id"],
                "constituency_id": c["constituency_id"],
                "electors": electors,
                "votes_polled": votes_polled,
                "turnout_pct": turnout_pct,
            })

    return candidates, turnout


def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--outdir", default="../data/raw")
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    os.makedirs(args.outdir, exist_ok=True)

    states = gen_states()
    constituencies = gen_constituencies(rng, states)
    parties = gen_parties()
    elections = gen_elections()
    candidates, turnout = gen_candidates_and_turnout(rng, elections, constituencies, parties)

    write_csv(f"{args.outdir}/states.csv", states, ["state_id", "state_name", "region", "seats"])
    write_csv(f"{args.outdir}/constituencies.csv", constituencies,
              ["constituency_id", "constituency_name", "state_id", "reserved_category", "area_type"])
    write_csv(f"{args.outdir}/parties.csv", parties, ["party_id", "party_name", "alliance", "ideology_tag"])
    write_csv(f"{args.outdir}/elections.csv", elections, ["election_id", "year", "election_name"])
    write_csv(f"{args.outdir}/candidates.csv", candidates,
              ["candidate_id", "election_id", "constituency_id", "party_id", "candidate_name",
               "gender", "age", "votes_secured", "vote_share_pct", "is_winner"])
    write_csv(f"{args.outdir}/turnout.csv", turnout,
              ["election_id", "constituency_id", "electors", "votes_polled", "turnout_pct"])

    print(f"Generated {len(states)} states/UTs, {len(constituencies)} constituencies, "
          f"{len(parties)} parties, {len(elections)} elections, "
          f"{len(candidates)} candidate records, {len(turnout)} turnout records -> {args.outdir}")


if __name__ == "__main__":
    main()
