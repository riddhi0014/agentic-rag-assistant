"""Quick manual check: print one Notion page without using MCP."""

import os
import sys

from project_mcp.config import ConfigError, get_notion_token
from project_mcp.notion.api import NotionError, read_page


def main() -> None:
    try:
        token = get_notion_token()  # importing config also loads .env
        page_id = os.getenv("NOTION_PAGE_ID")
        if not page_id:
            sys.exit("NOTION_PAGE_ID is missing from your .env file.")
        print(read_page(page_id, token))
    except (ConfigError, NotionError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()