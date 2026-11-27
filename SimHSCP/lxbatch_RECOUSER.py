import os
import sys
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--input_d")
parser.add_argument("--output_d")
parser.add_argument("--process")
input_d = parser.parse_args().input_d
output_d = parser.parse_args().output_d
process = parser.parse_args().process

list_f = os.listdir(input_d)#.listdir()

submit_command = open("mysubmitRECOUSER_"+process+".sh","w")
sub_file = open("submission_RECOUSER_"+process+".sub","w")
sub_file.write("executable            = submit_RECOUSER_"+process+"/hello_world_$(ProcId).sh \n")
sub_file.write("output                = log_RECOUSER_"+process+"/hello.$(ProcId).out \n")
sub_file.write("error                 = log_RECOUSER_"+process+"/hello.$(ProcId).err \n")
sub_file.write("log                   = log_RECOUSER_"+process+"/hello.$(ProcId).log \n")
sub_file.write('+JobFlavour = "workday" \n')
sub_file.write('+AccountingGroup = "group_u_CMST3.all" \n')
# sub_file.write("transfer_output_files = \n")
# sub_file.write("should_transfer_files = YES\n")
# sub_file.write("when_to_transfer_output = ON_EXIT\n")
sub_file.write("queue "+str(len(list_f))+"\n")


submit_command.write("mkdir -p submit_RECOUSER_"+process+" \n")
submit_command.write("mkdir -p log_RECOUSER_"+process+" \n")

for i in range(0,len(list_f)):
  exe_file = open("submit_RECOUSER_"+process+"/hello_world_"+str(i)+".sh","w")

#!/bin/bash
  exe_file.write('#!/bin/bash \n')
  exe_file.write('source /cvmfs/cms.cern.ch/cmsset_default.sh \n')
  exe_file.write('cd /eos/user/f/flarover/HSCP_2025/Simulation/HSCP/CMSSW_14_0_18/src/condor \n')
  exe_file.write('eval `scramv1 runtime -sh` # cmsenv is an alias not on the workers \n')
  exe_file.write('echo $CMSSW_BASE "is the CMSSW we created on the local worker node" \n')
  exe_file.write('cd /afs/cern.ch/user/f/flarover/HSCP_condor_sub/SimHSCP/submit_RECOUSER_'+process+' \n')
  exe_file.write('cd submit_RECOUSER_'+process +' \n')
  #exe_file.write("cmsRun run_RECOUSER_"+str(i)+".py \n ")
  exe_file.write('export TMP_OUTPUT="$_CONDOR_SCRATCH_DIR/my_output.root" \n')
  exe_file.write("cmsRun run_RECOUSER_"+str(i)+".py outputFile=$TMP_OUTPUT \n ")
  exe_file.write("xrdcp -f $TMP_OUTPUT root://eosuser.cern.ch/"+output_d+"/RECOUSER_"+str(i)+".root \n")
  exe_file.close()
  submit_command.write("python3 replace.py --skeleton run_RECOUSER.py --output_py submit_RECOUSER_"+process+"/run_RECOUSER_"+str(i)+".py --input_root "+input_d+"/"+list_f[i]+" --output_root "+output_d+"/RECOUSER_"+list_f[i]+" --seed dummy \n\n") 

submit_command.write("condor_submit submission_RECOUSER_"+process+".sub")
sub_file.close()
submit_command.close()
