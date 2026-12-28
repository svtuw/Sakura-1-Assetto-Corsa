# run.sh <P python> <suffix> <W> <H> <list...>  films the lists one after the other
P=$1; X=$2; W=$3; H=$4; shift 4; G=ks_porsche_911_gt3_r_2016; G3=$G,ks_mercedes_amg_gt3,ks_ferrari_488_gt3
for l in "$@"; do case $l in *nord) A="ks_nordschleife nordschleife 32"; O=$G;; *brain) A="gb_brainerd donnybrooke 24"; O=$G3;; *ozark) A="ozarks_raceway - 70"; O=$G;; esac
echo "#### $l"; $P tools/film.py tools/$l.lua $l$X $W $H $A 300 $O; $P tools/sheet.py $l$X; done
