"""V4/V5 production entry point. e.g. python -B scripts/render-duo.py teaser --version both"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'dual'))
from release import main
if __name__=='__main__':main()
