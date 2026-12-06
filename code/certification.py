"""Exact arithmetic for the paper's local compression and fixed-path rule.

No empirical input is bundled. The caller supplies normalized positive rows,
nonnegative rational weights summing to 1, eligible reference identities,
a fixed order starting with STC (index 0), and any stipulated gains.
This is not the full ESTI optimization, or a physical safety certificate.
"""
from fractions import Fraction as Q


def minimum_range(intervals):
    """Proposition 1: return the exact minimum and an attaining vector."""
    bounds = [(Q(l), Q(u)) for l, u in intervals]
    if len(bounds) < 2 or any(l > u for l, u in bounds):
        raise ValueError('need at least two nonempty intervals')
    v = min(u for l, u in bounds)
    selected = [max(l, min(u, v)) for l, u in bounds]
    width = max(Q(0), max(l for l, u in bounds) - v)
    assert max(selected) - min(selected) == width
    return width, selected


def coupled_local_range(A, B, x, delta):
    """Exact minimum of scaled reference spread at a FIXED prefix and x.
    Not a common-path first-stop guarantee. The unscaled spread is width/x.
    """
    A, B = list(map(Q, A)), list(map(Q, B))
    x, delta = Q(x), Q(delta)
    if len(A) != len(B) or x <= 0 or not 0 <= delta < 1 or min(A+B, default=-1) < 0:
        raise ValueError('invalid coupled-gain inputs')
    return minimum_range([(x*a+(1-delta)*b, x*a+(1+delta)*b) for a,b in zip(A,B)])


def fixed_path(rows, held, bank, weights, order, *, block=None, x=1, q=None):
    """One realized gain assignment, retained across all prefixes.
    Fixed held responses; calibrated remaining reference responses only.
    Ties are invalid if a nonzero sign is accepted on a zero full contrast.
    All prefixes are returned for teaching; only the FIRST acceptance counts.
    """
    rows = {str(k): tuple(map(Q, v)) for k,v in rows.items()}
    a,b = map(str, held)
    if a == b or a not in rows or b not in rows:
        raise ValueError('invalid held pair')
    n=len(rows[a]); weights=tuple(map(Q,weights)); order=tuple(order)
    if n<2 or len(weights)!=n or min(weights)<0 or sum(weights)!=1:
        raise ValueError('weights must be nonnegative and sum to one')
    if any(len(v)!=n or v[0]!=1 or min(v)<=0 for v in rows.values()):
        raise ValueError('rows must be positive, STC-normalized, and equally sized')
    if len(order)!=n or set(order)!=set(range(n)) or order[0]!=0:
        raise ValueError('order must be a complete permutation beginning at STC')
    eligible=sorted(set(map(str,bank))-{a,b})
    if len(eligible)<2 or any(k not in rows for k in eligible):
        raise ValueError('need at least two eligible known references')
    x=Q(x); block=tuple(0 for _ in range(n)) if block is None else tuple(block)
    q={} if q is None else {str(k):Q(v) for k,v in q.items()}
    if x<=0 or len(block)!=n or block[0]!=0 or any(v not in (0,1) for v in block) or any(v<=0 for v in q.values()):
        raise ValueError('invalid fixed gain assignment')
    diff=[w*(u-v) for w,u,v in zip(weights,rows[a],rows[b])]; full=sum(diff)
    first=None; trace=[]
    for h in range(1,n):
        visited=order[:h+1]; remaining=order[h+1:]
        D=sum(diff[j] for j in visited)
        r=[sum(weights[j]*rows[k][j]*(q.get(k,Q(1))/x if block[j] else 1) for j in remaining) for k in eligible]
        spread=max(r)-min(r); accepts=abs(D)>spread
        if first is None and accepts: first=(h, D, spread)
        trace.append({'conditions':h+1,'D':D,'spread':spread,'acceptance_predicate':accepts})
    status='NO_ACCEPTANCE' if first is None else 'RECORDED_SIGN_AGREES' if first[1]*full>0 else 'WRONG_OR_TIE_INVALID'
    return {'full':full,'first':first,'status':status,'trace':trace,'physical_stop':'HOLD'}
