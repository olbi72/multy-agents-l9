from pathlib import Path
import json

from fastmcp import FastMCP

from config import settings
from tools import save_report_raw


mcp = FastMCP("ReportMCP")


@mcp.tool
def save_report(filename: str, content: str) -> str:
    return save_report_raw(filename, content)


@mcp.resource("resource://output-dir")
def output_dir_resource() -> str:
    output_path = Path(settings.output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    saved_reports = sorted(
        [item.name for item in output_path.iterdir() if item.is_file()]
    )

    return json.dumps(
        {
            "output_dir": str(output_path.resolve()),
            "saved_reports": saved_reports,
        },
        ensure_ascii=False,
        indent=2,
    )


if __name__ == "__main__":
    mcp.run(transport="http", host="127.0.0.1", port=settings.report_mcp_port)