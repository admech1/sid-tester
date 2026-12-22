# route.sh in.dsn out.ses passes secs
D=$PWD;d=$(mktemp -d);cp $1 $d/r.dsn;cd $d
timeout ${4:-100} xvfb-run -a java -Xmx3g -jar ~/fr/freerouting-1.9.0.jar -da -de r.dsn -do r.ses -mp $3 > log.txt 2>&1
grep -iE "pass|unrouted|incompl|Exception" log.txt | tail -4 | cut -c1-260; cp log.txt $D/$2.log;[ -f r.ses ] && cp r.ses $D/$2 && echo saved
