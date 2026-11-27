import os
import sys
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--skeleton")
parser.add_argument("--input_root")
parser.add_argument("--output_root")
parser.add_argument("--seed")
parser.add_argument("--output_py")
parser.add_argument("--m17")
parser.add_argument("--m32")
input_root = parser.parse_args().input_root
output_root = parser.parse_args().output_root
seed = parser.parse_args().seed
output_py = parser.parse_args().output_py
skeleton = parser.parse_args().skeleton
m17 = parser.parse_args().m17
m32 = parser.parse_args().m32
phasespace = 2*float(m17)
width = 0.0053 * float(m32)

fin = open(skeleton, "rt")
#output file to write the result to
fout = open(output_py, "wt")
#for each line in the input file
for line in fin:
   #read replace the string and write to output file
   if '##MYOUTPUT##' in line:
      fout.write(line.replace('##MYOUTPUT##', output_root))
   elif '##MYINPUT##' in line:
      fout.write(line.replace('##MYINPUT##', input_root))
   elif '##SEED##' in line:
      fout.write(line.replace('##SEED##', seed))
   elif '##M17##' in line:
      fout.write(line.replace('##M17##', str(int(m17))))
   elif '##M32##' in line:
      fout.write(line.replace('##M32##', str(int(m32))))
   elif '##PHASESPACE##' in line:
      fout.write(line.replace('##PHASESPACE##', str(phasespace)))
   elif '##WIDTH##' in line:
      fout.write(line.replace('##WIDTH##', str(width)))
   else:
      fout.write(line)
#close input and output files
fin.close()
fout.close()
