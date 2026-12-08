#!/usr/bin/env python3
import os,runpy,sys
from pathlib import Path as P
p=P(__file__).resolve()
r=f"{os.getenv('FLOW_DIR') or p.parents[2]/'FLOW'}/tools/flow_sabotage_runner.py"
sys.argv[:1]=[r,str(p)[:-2]+"json"]
runpy.run_path(r,None,"__main__")
