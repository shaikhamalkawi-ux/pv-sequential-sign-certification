#!/usr/bin/env python3
"""Numerical cross-check of stored CEC simulation using diode voltage as variable.
Not a replay of database selection or a distinct physical model. Python 3 + SciPy.
Original P1 input: 82184469c319a81977db55a43bc145f6b89993c39ec5d090786fa20efe6f91fe.
CEC parameter law: pvlib 0.13.1 calcparams_cec/De Soto (documented defaults).
"""
import argparse, csv, hashlib, io, json, math, zipfile
from pathlib import Path
from scipy.constants import physical_constants
from scipy.optimize import brentq
import scipy

def solve(p,g,t,rs_factor,rsh_factor):
    # Define the equation directly in internal diode voltage y = V + I Rs.
    k=physical_constants['Boltzmann constant in eV/K'][0]
    T=t+273.15; T0=298.15; E0=1.121; E=E0*(1-.0002677*(T-T0))
    IL=g/1000*(p['I_L_ref']+p['alpha_sc']*(1-p['Adjust']/100)*(T-T0))
    I0=p['I_o_ref']*(T/T0)**3*math.exp(E0/(k*T0)-E/(k*T))
    Rs=p['R_s']*rs_factor; Rsh=p['R_sh_ref']*rsh_factor*1000/g; a=p['a_ref']*T/T0
    def I(y): return IL-I0*math.expm1(y/a)-y/Rsh
    def dI(y):return -I0/a*math.exp(y/a)-1/Rsh
    def V(y):return y-Rs*I(y)
    def grad(y):return I(y)+(y-2*Rs*I(y))*dI(y)
    # At this upper bound I <= 0, so it brackets the zero-current point.
    hi=a*math.log1p(IL/I0)
    voc=brentq(I,0,hi,xtol=1e-13)
    ysc=brentq(V,0,voc,xtol=1e-13)
    ym=brentq(grad,ysc,voc,xtol=1e-13)
    isc=I(ysc); im=I(ym); vm=V(ym)
    assert 0<im<isc and 0<vm<voc
    return {'Isc_A':isc,'Voc_V':voc,'Imp_A':im,'Vmp_V':vm,'Pmp_W':im*vm}, (I,V,voc,ysc)

def main(a):
    assert __debug__
    raw=a.p1.read_bytes(); assert hashlib.sha256(raw).hexdigest()=='82184469c319a81977db55a43bc145f6b89993c39ec5d090786fa20efe6f91fe'
    z=zipfile.ZipFile(io.BytesIO(raw));assert z.testzip() is None
    def rows(n):return list(csv.DictReader(io.StringIO(z.read(n).decode())))
    P={int(r['module_index']):{k:float(r[k]) for k in ['I_L_ref','I_o_ref','alpha_sc','Adjust','R_s','R_sh_ref','a_ref']} for r in rows('selected_CEC_parameters.csv')}
    prot=json.loads(z.read('protocol.json')); cases=prot['scenarios_Gscale_Tshift_RsScale_RshRefScale'];mx={k:0. for k in ('Isc_A','Voc_V','Imp_A','Vmp_V','Pmp_W')}; errs=[]; solutions={}
    for r in rows('power_matrix_SIMULATED.csv'):
        i=int(r['module_index']);g=float(r['simulator_G']);t=float(r['simulator_T']);gs,dt,rs,rsh=cases[r['scenario']];assert abs(g-float(r['nominal_G'])*gs)<1e-9 and abs(t-float(r['nominal_T'])-dt)<1e-9
        val, sol=solve(P[i],g,t,rs,rsh);solutions[r['scenario'],i,int(r['nominal_G']),int(r['nominal_T'])]=sol
        for k,v in val.items():
            e=abs(v-float(r[k]))/max(abs(v),1e-12);mx[k]=max(mx[k],e); assert e<2e-6,(r,k,e)
        errs.append(max(abs(v-float(r[k]))/abs(v) for k,v in val.items()))
    assert len(errs)==len(solutions)==1176
    mcurve=0.;n=0
    for r in rows('representative_IV_curves_SIMULATED.csv'):
        I,V,voc,ysc=solutions[r['scenario'],int(r['module_index']),int(r['G']),int(r['T'])];v=float(r['V']);y=brentq(lambda y:V(y)-v,0,voc+1e-8,xtol=1e-13);err=abs(I(y)-float(r['I']));assert err<2e-6; mcurve=max(mcurve,err);n+=1
    assert n==15876
    q={'status':'PASS_NUMERICAL_SAME_MODEL_CROSSCHECK','matrix_rows':len(errs),'scalar_comparisons':len(errs)*5,'curve_points':n,'max_relative_difference_by_quantity':mx,'max_absolute_curve_current_difference_A':mcurve,'relative_tolerance':2e-6,'curve_current_absolute_tolerance_A':2e-6,'scipy':scipy.__version__,'scope':'Independent scalar diode-voltage root formulation from stored selected parameters and frozen scenarios; same CEC model, no source-database selection replay, no physical measurements or new experimental evidence.'}
    a.out.write_text(json.dumps(q,indent=2,sort_keys=True)+'\n');print(json.dumps(q,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--p1',type=Path,required=True);p.add_argument('--out',type=Path,required=True);main(p.parse_args())
