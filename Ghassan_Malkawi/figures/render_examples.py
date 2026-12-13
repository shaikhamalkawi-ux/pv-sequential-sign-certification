from pathlib import Path
from fractions import Fraction as Q
from itertools import combinations
import json,math,shutil
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib import rcParams
O=Path(__file__).resolve().parent/'figwork'; O.mkdir(exist_ok=True)
rcParams.update({'font.family':'DejaVu Sans','font.size':10.5,'pdf.fonttype':42,'axes.linewidth':.85,'savefig.facecolor':'white','figure.facecolor':'white'})
BLUE='#176a83'; ORANGE='#a85e21'; RED='#9f3232'; DARK='#182a36'; GRAY='#52616d'; LT='#f1f4f5'
def save(fig,name):
 fig.savefig(O/(name+'.pdf'),bbox_inches='tight',pad_inches=.10,metadata={'CreationDate':None,'ModDate':None}); fig.savefig(O/(name+'.png'),dpi=180,bbox_inches='tight',pad_inches=.10);plt.close(fig)
def box(ax,x,y,w,h,text,edge=GRAY,fill='white',fs=10.3,bold=False):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.025,rounding_size=.08',ec=edge,fc=fill,lw=1.15));ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=fs,color=DARK,weight='bold' if bold else 'normal',linespacing=1.23)
def arrow(ax,a,b,color=GRAY):ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=11,color=color,lw=1.3))
# Information regimes: short lines, no overflow or arrows through labels.
fig,ax=plt.subplots(figsize=(7.7,3.35));ax.set_xlim(0,12);ax.set_ylim(0,4.25);ax.axis('off')
for i,(a,b,c,col) in enumerate([
 ('Complete held\nresponses','Full held vectors\nknown at decision','Compute full F;\nno new pair cells',BLUE),
 ('Recorded-panel\nreplay','Full panel certified offline;\nthen reveal prefixes','Conditional\nfirst-stop\naccess count',ORANGE),
 ('New, unseen\nheld responses','Observed prefix;\nunvisited targets\nunrestricted positive','No universal early\nnonzero sign',RED)]):
 y=2.72-i*1.18
 box(ax,.1,y,3.0,.98,a,col,LT,10.2,True);box(ax,3.55,y,4.55,.98,b,GRAY,'white',10.1);box(ax,8.6,y,3.28,.98,c,col,'white',10.1,True)
 arrow(ax,(3.15,y+.49),(3.50,y+.49));arrow(ax,(8.16,y+.49),(8.55,y+.49))
for x,t in [(1.6,'Information regime'),(5.8,'Available information'),(10.24,'Admissible conclusion')]:ax.text(x,4.05,t,ha='center',fontsize=10.6,weight='bold',color=DARK)
save(fig,'Fig12_InformationRegimes')

from pathlib import Path
from fractions import Fraction as Q
import json, shutil, re
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch
from matplotlib import rcParams
O=Path(__file__).resolve().parent/'figwork';O.mkdir(exist_ok=True)
rcParams.update({'font.family':'DejaVu Sans','font.size':10.5,'pdf.fonttype':42,'axes.linewidth':.85,'savefig.facecolor':'white','figure.facecolor':'white'})
B='#176a83';A='#a85e21';R='#9f3232';D='#182a36';G='#52616d';L='#eef3f5'
def save(f,n):
 f.savefig(O/(n+'.pdf'),bbox_inches='tight',pad_inches=.10,metadata={'CreationDate':None,'ModDate':None}); f.savefig(O/(n+'.png'),dpi=170,bbox_inches='tight',pad_inches=.10);plt.close(f)
def box(ax,x,y,w,h,t,edge=G,fill='white',fs=10,bold=False):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.02,rounding_size=.06',ec=edge,fc=fill,lw=1.1));ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=fs,color=D,weight='bold' if bold else 'normal',linespacing=1.19)
def arrow(ax,a,b,color=G):ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=12,color=color,lw=1.25))
fig,axs=plt.subplots(2,1,figsize=(7.3,4.3),gridspec_kw={'height_ratios':[1.22,1],'hspace':.49})
ax=axs[0];ax.plot([0,1],[-.1,.1],color=B,lw=2.4,label=r'$F=D_2=(2\lambda-1)/10$');ax.axhline(0,color=G,lw=.75);ax.axvline(.5,color=G,ls=':',lw=1);ax.scatter([.5],[0],s=65,facecolor='white',edgecolor=R,lw=1.5,zorder=4);ax.scatter([.5],[.2],s=54,marker='D',color=R,zorder=4);ax.annotate(r'$D_3=1/5$ at the tie',(.5,.2),xytext=(.59,.18),fontsize=10,color=R,arrowprops={'arrowstyle':'-','color':R});ax.annotate(r'$D_2=F=0$: continue',(.5,0),xytext=(.08,.08),fontsize=10,arrowprops={'arrowstyle':'-','color':G});ax.set(xlim=(-.025,1.025),ylim=(-.12,.24),ylabel='Signed contrast');ax.set_xticks([0,.25,.5,.75,1]);ax.legend(loc='lower right',frameon=False,fontsize=9.5);ax.spines[['right','top']].set_visible(False);ax.set_title('(a) Exact tie event in a synthetic five-condition example',loc='left',fontsize=11,weight='bold')
ax=axs[1];ax.set_xlim(-.025,1.025);ax.set_ylim(-.65,2.65);ax.set_yticks([2,1,0],['First acceptance','Strict-opposite failure','Tie-invalid failure']);ax.axvline(.5,ls=':',color=G,lw=1);ax.hlines(2,0,.5,color=B,lw=3);ax.hlines(2,.5,1,color=B,lw=3);ax.scatter([0,1],[2,2],color=B,s=28,zorder=4);ax.scatter([.5],[2],marker='D',color=R,s=47,zorder=6);ax.text(.22,2.27,'h = 2',ha='center',fontsize=10,color=B);ax.text(.77,2.27,'h = 2',ha='center',fontsize=10,color=B);ax.text(.535,1.51,'h = 3',ha='left',fontsize=10,color=R);ax.text(.5,1,'empty set',ha='center',va='center',fontsize=10,color=G,bbox={'facecolor':'white','edgecolor':'none','pad':1});ax.scatter([.5],[0],marker='D',s=54,color=R,zorder=5);ax.text(.54,0,r'Only $\{1/2\}$',ha='left',va='center',fontsize=10,color=R);ax.set_xticks([0,.25,.5,.75,1]);ax.set_xlabel(r'Weight coordinate $\lambda$');ax.spines[['right','top','left']].set_visible(False);ax.tick_params(axis='y',length=0,labelsize=9.5);ax.set_title('(b) An isolated failure is invisible to interval length',loc='left',fontsize=11,weight='bold');fig.subplots_adjust(left=.26,right=.98,top=.92,bottom=.14);save(fig,'Fig19_ExactIsolatedEvent')
