import sys; sys.path.insert(0,'/home/user/gurbani-timestamper/lib')
import v5align as V
a,t0,t1=int(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3])
F=V.Features(V.load_audio(f'/tmp/claude-0/s/362291859408/scratchpad/work/audio/ang{a}.mp3'))
print(' t      lvl  per  V Q H  burst fric von voff mid flux')
for i in range(F.i(t0),F.i(t1)):
    print(f"{i*0.01:.2f} {F.lvl[i]:.2f} {F.per[i]:.2f} {int(F.voiced[i])} {int(F.quiet[i])} {int(F.hiss[i])}  {F.burst[i]:.2f} {F.fric_on[i]:.2f} {F.v_on[i]:.2f} {F.v_off[i]:.2f} {F.mid[i]:.0f} {F.flux[i]:.2f}")
