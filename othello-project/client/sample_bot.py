from __future__ import annotations

import asyncio
import logging

from client.bot_client import BotClient, build_arg_parser
from client.engine import OthelloEngine

def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    args = build_arg_parser().parse_args()
    client = BotClient(
        server_url=args.server_url,
        tournament_name=args.tournament_name,
        username=args.username,
        choose_move=OthelloEngine().choose_move,
    )
    asyncio.run(client.run_forever())


if __name__ == "__main__":
    main()
