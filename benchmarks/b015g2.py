import pathlib, subprocess, sys, time, statistics
p=pathlib.Path(sys.argv[1]); expected=[int(x) for x in (p/'expected').read_text().splitlines()]
def run(args): return subprocess.run(args,cwd=p,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE).stdout
for i,v in enumerate(expected):
 f=p/f'rgb{i}';f.chmod(0o700);assert run([str(f)])==v.to_bytes(3,'little')
for lang,cmd in [('C',['cc','-O3','-c','ref.c','-o','ref.o']),('Rust',['rustc','--edition=2021','--crate-type=lib','-C','opt-level=3','-C','overflow-checks=yes','-D','unsafe-code','-A','unused_variables','--emit=obj','ref.rs','-o','ref.o'])]:
 times=[]
 for i in range(6):
  t=time.perf_counter_ns();run(cmd);dt=time.perf_counter_ns()-t
  if i: times.append(dt)
 print(lang,'BATCH_OBJECT_NS_MEDIAN',statistics.median(times),'OBJECT_BYTES',(p/'ref.o').stat().st_size,flush=True)
 print(run(['size','-A','ref.o']).decode())
for lang in ['C','Rust']:
 if lang=='C':
  src=(p/'ref.c').read_text()+'\n#include <stdio.h>\nint main(void){\n'+''.join(f'printf("%u\\n", f{i}());\n' for i in range(100))+'return 0;}\n';(p/'main.c').write_text(src);cmd=['cc','-O3','main.c','-o','refexe']
 else:
  src=(p/'ref.rs').read_text()+'\nfn main(){\n'+''.join(f'println!("{{}}", f{i}());\n' for i in range(100))+'}\n';(p/'main.rs').write_text(src);cmd=['rustc','--edition=2021','-C','opt-level=3','-C','overflow-checks=yes','-D','unsafe-code','-A','unused_variables','main.rs','-o','refexe']
 run(cmd);assert [int(x) for x in run([str(p/'refexe')]).splitlines()]==expected
 print(lang,'BATCH_EXE_BYTES',(p/'refexe').stat().st_size,flush=True)
print('B015G2_EXTERNAL: PASS')
