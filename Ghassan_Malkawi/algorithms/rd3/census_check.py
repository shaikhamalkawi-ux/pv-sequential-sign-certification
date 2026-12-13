from multipanel import *
P=panels();out={}
for n,tag in [('ESTI14','ESTI'),('CFV14','CFV'),('CocoaEugene14','CocoaEugene'),('Golden14','Golden')]:
    p=P[n];gs,_=groups_for(p,Q(0));o=NominalOracle(gs);path=ROOT/'prior_archives/Scientific_Budget_Audit_RETAINED/results'/f'{tag}_census.csv'
    old={int(r['bank_mask']):(r['safe']=='True',r['bank']) for r in csv.DictReader(open(path)) if r['window']=='full'};m=ExplicitMaster(len(p.names),gs,4,len(p.names));assert set(old)==set(m.masks)
    safe=0;diff=[]
    for mask in m.masks:
        assert old[mask][1]=='|'.join(member(mask,p.names));ans=o(mask)[0]=='SAFE';safe+=ans
        if ans!=old[mask][0]:diff.append(mask)
    out[n]={'bank_checks':len(old),'safe':safe,'archived_safe':sum(v[0] for v in old.values()),'disagreements':diff,'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest()};print(n,out[n],flush=True);assert not diff
    dump(OUT/'nominal_census_check.json',out)
