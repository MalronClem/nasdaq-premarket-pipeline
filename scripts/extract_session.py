import datetime as dt
import os
import sys

import databento as db
from dotenv import load_dotenv

from market_pipeline.extraction import get_session_candles, get_session_cost

MAX_SESSION_COST = 0.01
NB_CANDLES_PER_SESSION = 1380


def main():
    load_dotenv()
    db_api_key = os.getenv("DATABENTO_API_KEY")
    client = db.Historical(db_api_key)

    session_cost = get_session_cost(client, dt.date(2026, 11, 17))
    print(f"Session cost: {session_cost}")
    if session_cost < MAX_SESSION_COST:
        print(f"Session cost is less than ${MAX_SESSION_COST:.3f}, proceeding with extraction.")
        session_candles = get_session_candles(client, dt.date(2026, 11, 17))
        print(session_candles.head())
        print("\n")
        print(session_candles.tail())
        print("\n")
        print("Total candles extracted:", len(session_candles))
        if len(session_candles) == NB_CANDLES_PER_SESSION:
            print("The session is complete.")
        else:
            print("The session is incomplete.")
        print("Extraction completed successfully.")
    else:
        sys.exit(f"Session cost is greater than ${MAX_SESSION_COST:.3f}, skipping extraction.")


if __name__ == "__main__":
    main()
