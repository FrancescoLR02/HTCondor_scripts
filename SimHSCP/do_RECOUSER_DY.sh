#!/bin/bash


mkdir -p /eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/RECOUSER/Zmumu/SIM_5
mkdir -p submit_RECOUSER_DY_5
python3 lxbatch_RECOUSER.py --input_d=/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/Zmumu/DY/GENSIMRAW_0 --output_d=/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/RECOUSER/Zmumu/SIM_5 --process=DY_5
sh mysubmitRECOUSER_DY_5.sh
