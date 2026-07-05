"""
etl_pipeline.py

Pandas-based ETL/transformation layer. Reads the raw CSVs and produces
curated, analysis-ready tables used by the MySQL load step, Excel workbook,
Power BI, and Tableau.

Outputs (written to --outdir, default ../data/curated):
  - results_master.csv       : one row per constituency/election with winner details (denormalized, analysis-friendly)
  - party_seat_tally.csv     : seats won per party per election
  - state_summary.csv        : seats/turnout summary per state per election
  - turnout_trends.csv       : national + regional turnout trend across elections
  - margin_of_victory.csv    : winning margin (votes & %) per constituency/election
  - gender_representation.csv: candidate & winner gender splits per election
  - close_contests.csv       : closest 20 contests per election by margin %

Usage:
    python3 etl_pipeline.py --raw ../data/raw --out ../data/curated
"""
import argparse
import os
import pandas as pd


def load_raw(raw_dir):
    states = pd.read_csv(f"{raw_dir}/states.csv")
    constituencies = pd.read_csv(f"{raw_dir}/constituencies.csv")
    parties = pd.read_csv(f"{raw_dir}/parties.csv")
    elections = pd.read_csv(f"{raw_dir}/elections.csv")
    candidates = pd.read_csv(f"{raw_dir}/candidates.csv")
    turnout = pd.read_csv(f"{raw_dir}/turnout.csv")
    return states, constituencies, parties, elections, candidates, turnout


def build_results_master(candidates, constituencies, states, parties, elections, turnout):
    winners = candidates[candidates["is_winner"] == 1].copy()

    df = (
        winners
        .merge(constituencies, on="constituency_id")
        .merge(states, on="state_id")
        .merge(parties, on="party_id")
        .merge(elections, on="election_id")
        .merge(turnout, on=["election_id", "constituency_id"])
    )

    return df[[
        "election_id", "year", "election_name",
        "state_id", "state_name", "region",
        "constituency_id", "constituency_name", "reserved_category", "area_type",
        "candidate_name", "gender", "age",
        "party_id", "party_name", "alliance", "ideology_tag",
        "votes_secured", "vote_share_pct",
        "electors", "votes_polled", "turnout_pct",
    ]].sort_values(["year", "state_name", "constituency_name"])


def build_party_seat_tally(results_master):
    tally = (
        results_master
        .groupby(["year", "election_name", "party_id", "party_name", "alliance"])
        .size()
        .reset_index(name="seats_won")
    )
    tally["seat_share_pct"] = (
        tally.groupby("year")["seats_won"].transform(lambda s: round(100 * s / s.sum(), 2))
    )
    return tally.sort_values(["year", "seats_won"], ascending=[True, False])


def build_state_summary(results_master, turnout, constituencies, states, elections):
    turnout_full = turnout.merge(constituencies, on="constituency_id").merge(states, on="state_id")
    turnout_full = turnout_full.merge(elections, on="election_id")

    state_turnout = (
        turnout_full
        .groupby(["year", "election_name", "state_id", "state_name", "region"])
        .agg(avg_turnout_pct=("turnout_pct", "mean"), total_electors=("electors", "sum"),
             total_votes_polled=("votes_polled", "sum"))
        .reset_index()
    )
    state_turnout["avg_turnout_pct"] = state_turnout["avg_turnout_pct"].round(2)

    seats_by_state = (
        results_master
        .groupby(["year", "state_id"])
        .size()
        .reset_index(name="constituencies_declared")
    )

    dominant_party = (
        results_master
        .groupby(["year", "state_id", "party_name"])
        .size()
        .reset_index(name="seats")
        .sort_values(["year", "state_id", "seats"], ascending=[True, True, False])
        .drop_duplicates(subset=["year", "state_id"])
        .rename(columns={"party_name": "leading_party", "seats": "leading_party_seats"})
        [["year", "state_id", "leading_party", "leading_party_seats"]]
    )

    out = state_turnout.merge(seats_by_state, on=["year", "state_id"]).merge(
        dominant_party, on=["year", "state_id"])
    return out.sort_values(["year", "state_name"])


def build_turnout_trends(turnout, elections, constituencies, states):
    merged = turnout.merge(elections, on="election_id").merge(constituencies, on="constituency_id").merge(
        states, on="state_id")

    national = (
        merged.groupby(["year", "election_name"])
        .agg(national_avg_turnout_pct=("turnout_pct", "mean"),
             total_electors=("electors", "sum"), total_votes_polled=("votes_polled", "sum"))
        .reset_index()
    )
    national["national_avg_turnout_pct"] = national["national_avg_turnout_pct"].round(2)

    regional = (
        merged.groupby(["year", "region"])
        .agg(avg_turnout_pct=("turnout_pct", "mean"))
        .reset_index()
    )
    regional["avg_turnout_pct"] = regional["avg_turnout_pct"].round(2)
    regional_pivot = regional.pivot(index="year", columns="region", values="avg_turnout_pct").reset_index()

    return national.merge(regional_pivot, on="year")


def build_margin_of_victory(candidates, constituencies, states, elections):
    def margin_for_group(g):
        g = g.sort_values("votes_secured", ascending=False)
        winner = g.iloc[0]
        runner_up = g.iloc[1] if len(g) > 1 else None
        margin_votes = winner["votes_secured"] - (runner_up["votes_secured"] if runner_up is not None else 0)
        margin_pct = winner["vote_share_pct"] - (runner_up["vote_share_pct"] if runner_up is not None else 0)
        return pd.Series({
            "winner_name": winner["candidate_name"],
            "winner_party_id": winner["party_id"],
            "runner_up_name": runner_up["candidate_name"] if runner_up is not None else None,
            "runner_up_party_id": runner_up["party_id"] if runner_up is not None else None,
            "margin_votes": margin_votes,
            "margin_pct": round(margin_pct, 2),
        })

    grouped = candidates.groupby(["election_id", "constituency_id"]).apply(margin_for_group).reset_index()
    return grouped.merge(constituencies, on="constituency_id").merge(elections, on="election_id") \
        .merge(states, on="state_id")[[
            "election_id", "year", "state_name", "constituency_id", "constituency_name",
            "winner_name", "winner_party_id", "runner_up_name", "runner_up_party_id",
            "margin_votes", "margin_pct",
        ]].sort_values(["year", "margin_pct"])


def build_gender_representation(candidates, elections):
    all_candidates = (
        candidates.merge(elections, on="election_id")
        .groupby(["year", "gender"]).size().reset_index(name="candidates")
    )
    winners = (
        candidates[candidates["is_winner"] == 1].merge(elections, on="election_id")
        .groupby(["year", "gender"]).size().reset_index(name="winners")
    )
    out = all_candidates.merge(winners, on=["year", "gender"], how="left").fillna(0)
    out["winners"] = out["winners"].astype(int)
    out["win_rate_pct"] = round(100 * out["winners"] / out["candidates"], 2)
    return out.sort_values(["year", "gender"])


def build_close_contests(margin_of_victory, top_n=20):
    return (
        margin_of_victory
        .sort_values(["year", "margin_pct"])
        .groupby("year")
        .head(top_n)
        .reset_index(drop=True)
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", default="../data/raw")
    parser.add_argument("--out", default="../data/curated")
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)
    states, constituencies, parties, elections, candidates, turnout = load_raw(args.raw)

    results_master = build_results_master(candidates, constituencies, states, parties, elections, turnout)
    party_seat_tally = build_party_seat_tally(results_master)
    state_summary = build_state_summary(results_master, turnout, constituencies, states, elections)
    turnout_trends = build_turnout_trends(turnout, elections, constituencies, states)
    margin_of_victory = build_margin_of_victory(candidates, constituencies, states, elections)
    gender_representation = build_gender_representation(candidates, elections)
    close_contests = build_close_contests(margin_of_victory)

    results_master.to_csv(f"{args.out}/results_master.csv", index=False)
    party_seat_tally.to_csv(f"{args.out}/party_seat_tally.csv", index=False)
    state_summary.to_csv(f"{args.out}/state_summary.csv", index=False)
    turnout_trends.to_csv(f"{args.out}/turnout_trends.csv", index=False)
    margin_of_victory.to_csv(f"{args.out}/margin_of_victory.csv", index=False)
    gender_representation.to_csv(f"{args.out}/gender_representation.csv", index=False)
    close_contests.to_csv(f"{args.out}/close_contests.csv", index=False)

    print("Curated tables written to", args.out)
    for name, df in [
        ("results_master", results_master), ("party_seat_tally", party_seat_tally),
        ("state_summary", state_summary), ("turnout_trends", turnout_trends),
        ("margin_of_victory", margin_of_victory), ("gender_representation", gender_representation),
        ("close_contests", close_contests),
    ]:
        print(f"  {name}: {len(df)} rows")


if __name__ == "__main__":
    main()
