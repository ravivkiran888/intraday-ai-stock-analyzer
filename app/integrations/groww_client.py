import os
from typing import cast

from dotenv import load_dotenv
from growwapi import GrowwAPI


def create_groww_client() -> GrowwAPI:

    load_dotenv()  # Load environment variables from .env file
    api_key = os.environ["GROWW_API_KEY"]
    secret = os.environ["GROWW_API_SECRET"]
    access_token = cast(
        str,
        GrowwAPI.get_access_token(api_key=api_key, secret=secret),
    )
    return GrowwAPI(access_token)
