"""Runs before any test: make sure the tests can never reach the real Supabase database.

If a DATABASE_URL were set (for example in the .env file), the app would save to Supabase.
Blanking it here keeps every test on a temporary SQLite file. It is set to an empty value
rather than removed, because loading the .env file later will not overwrite a value that is
already there.
"""

import os

os.environ["DATABASE_URL"] = ""
