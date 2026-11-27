import os
import sys
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--nfiles")
parser.add_argument("--output_dfinal")
parser.add_argument("--m32")
parser.add_argument("--m17")
nfiles = parser.parse_args().nfiles
output_dfinal = parser.parse_args().output_dfinal
m17 = parser.parse_args().m17
m32 = parser.parse_args().m32

submit_command = open("mysubmitGENSIM_GluinoBall_mtauprime"+m17+".sh","w")
sub_file = open("submission_GENSIM_GluinoBall_mtauprime"+m17+".sub","w")
sub_file.write("executable            = submit_GENSIM_GluinoBall_mtauprime"+m17+"/hello_world_$(ProcId).sh \n")
sub_file.write("output                = log_GENSIM_GluinoBall_mtauprime"+m17+"/hello.$(ProcId).out \n")
sub_file.write("error                 = log_GENSIM_GluinoBall_mtauprime"+m17+"/hello.$(ProcId).err \n")
sub_file.write("log                   = log_GENSIM_GluinoBall_mtauprime"+m17+"/hello.$(ProcId).log \n")
sub_file.write('+JobFlavour = "tomorrow" \n')
sub_file.write('+AccountingGroup = "group_u_CMST3.all" \n')
sub_file.write("queue "+str(int(nfiles))+"\n")

#submit_command.write("mkdir submit_GENSIM_GluinoBall_mtauprime"+m17+" \n")
#submit_command.write("mkdir log_GENSIM_GluinoBall_mtauprime"+m17+" \n")

submit_command.write("mkdir -p submit_GENSIM_GluinoBall_mtauprime"+m17+" \n")
submit_command.write("mkdir -p output_GENSIM_GluinoBall_mtauprime"+m17+" \n")
submit_command.write("mkdir -p error_GENSIM_GluinoBall_mtauprime"+m17+" \n")
submit_command.write("mkdir -p log_GENSIM_GluinoBall_mtauprime"+m17+" \n")

for i in range(0,int(nfiles)):
  exe_file = open("submit_GENSIM_GluinoBall_mtauprime"+m17+"/hello_world_"+str(i)+".sh","w")

#!/bin/bash
  exe_file.write('#!/bin/bash \n')
  exe_file.write('source /cvmfs/cms.cern.ch/cmsset_default.sh \n')
  exe_file.write('cd /eos/user/f/flarover/HSCP_2025/Simulation/HSCP/CMSSW_14_0_18/src/condor \n')
  exe_file.write('eval `scramv1 runtime -sh` # cmsenv is an alias not on the workers \n')
  exe_file.write('echo $CMSSW_BASE "is the CMSSW we created on the local worker node" \n')
  exe_file.write('cd /afs/cern.ch/user/f/flarover/HSCP_condor_sub/SimHSCP/submit_GENSIM_GluinoBall_mtauprime'+m17+' \n')

  exe_file.write('export TMP_OUTPUT="$_CONDOR_SCRATCH_DIR/my_output.root" \n')
  exe_file.write('cmsRun run_signalGluinoBall_GENSIM_'+str(i)+'.py outputFile=$TMP_OUTPUT\n')
  exe_file.write('echo $PWD \n')
  exe_file.write('echo $(ls) \n')
  exe_file.write('xrdcp -f $TMP_OUTPUT root://eosuser.cern.ch/'+output_dfinal+'/GENSIM_'+str(i)+'.root \n')
  exe_file.close()
  submit_command.write("python3 replace_2D.py --skeleton run_signalGluinoBall_GENSIM.py --output_py submit_GENSIM_GluinoBall_mtauprime"+m17+"/run_signalGluinoBall_GENSIM_"+str(i)+".py --input_root dummy --output_root dummy --seed "+str(i+1)+" --m17 "+m17+" --m32 10000 \n\n") 
submit_command.write("condor_submit submission_GENSIM_GluinoBall_mtauprime"+m17+".sub")
sub_file.close()
submit_command.close()



