"""Each Windows build uses an isolated workspace; inputs remain read-only."""
from pathlib import Path
import os
def root():
 return Path(os.environ['SV3DS_TOOL_ROOT']).resolve() if os.environ.get('SV3DS_TOOL_ROOT') else Path(__file__).resolve().parents[1]
