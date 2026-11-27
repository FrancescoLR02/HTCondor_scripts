#!/bin/bash

masses=("1000" "1500" "2000" "2500" "3000" "3500" "4000" "4500" "5000" "5500" "6000")
#masses=("1000")


for mass in "${masses[@]}"; do 
   mkdir -p /eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/GluinoBall_${mass}
   mkdir -p /eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/GluinoBall_${mass}/GENSIM
   mkdir -p submit_GENSIM_GluinoBall_mtauprime${mass}
   python3  lxbatch_GENSIM_GluinoBall.py --output_d=/eos/user/f/flarover/HSCP_2025/Simulation/HSCP/CMSSW_14_0_18/src/condor --output_dfinal=/eos/cms/store/group/cmst3/group/slowmuons/AnalysisHSCP2025_Francesco/GluinoBall_${mass}/GENSIM --nfiles=50 --m17=${mass}
   sh mysubmitGENSIM_GluinoBall_mtauprime${mass}.sh

done
