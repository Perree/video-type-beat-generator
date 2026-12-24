"""lowseason CLI: el mismo de Sundown Silk, con su canal y su config."""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.lowseason_run import LOWSEASON
from scripts import sundown_run

if __name__ == '__main__':
    try:
        sundown_run.main(LOWSEASON, 'LOWSEASON', 'lowseason')
    except Exception as exc:
        cloud = os.environ.get('GITHUB_ACTIONS') == 'true'
        print(f'lowseason error: {type(exc).__name__ if cloud else exc}')
        sys.exit(1)
