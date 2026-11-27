#!/bin/bash

mkdir -p /eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/Zmumu/DY/GENSIMRAW_0
python3 lxbatch_GENSIMRAW.py --input_d=/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/Zmumu/DY/MC_generation/261014_155329/0000 --output_d=/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/Zmumu/DY/GENSIMRAW_0 --process=DY_0
condor_submit submission_GENSIMRAW_DY_0.sub